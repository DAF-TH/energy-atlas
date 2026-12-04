"""Compare the live Pages artifact with trusted, build-time checksum evidence."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
from time import sleep
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, Request, build_opener

if __package__:
    from .release_files import DEPLOYMENT_CONTROL_FILES, HTTP_PUBLIC, MANIFEST, PRODUCT, PUBLIC, SITE
else:
    from release_files import DEPLOYMENT_CONTROL_FILES, HTTP_PUBLIC, MANIFEST, PRODUCT, PUBLIC, SITE

MAX_FILE_BYTES = 4 * 1024 * 1024


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def parse_manifest(raw):
    expected = PUBLIC - {MANIFEST}
    entries = {}
    for line in raw.decode("ascii").splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  (.+)", line)
        if not match:
            raise ValueError("Invalid SHA-256 manifest entry.")
        digest, path = match.groups()
        if path not in expected or path in entries:
            raise ValueError(f"Unapproved or duplicate manifest path: {path!r}")
        entries[path] = digest
    if entries.keys() != expected:
        raise ValueError("Build manifest is missing allowlisted files.")
    return entries


def verify(base, trusted_manifest, revision, version):
    if base != SITE and not re.fullmatch(r"http://127\.0\.0\.1:[1-9][0-9]{0,4}/energy-atlas/", base):
        raise ValueError("Unapproved verification destination.")
    if not re.fullmatch(r"[a-f0-9]{40}", revision) or version != "1.0.0":
        raise ValueError("Invalid expected release identity.")
    entries = parse_manifest(trusted_manifest)
    opener = build_opener(NoRedirect())

    def fetch(path):
        # Paths come only from the public allowlist. Refresh release caches without following redirects.
        request = Request(f"{base}{path}?revision={revision}", headers={"Cache-Control": "no-cache"})
        try:
            with opener.open(request, timeout=10) as response:
                if response.status != 200:
                    raise ValueError(f"Expected HTTP 200 for {path}.")
                content = response.read(MAX_FILE_BYTES + 1)
        except URLError as exc:
            exc.add_note(f"Public file: {path}")
            raise
        if len(content) > MAX_FILE_BYTES:
            raise ValueError(f"Published file exceeds verification limit: {path}")
        return content

    if fetch(MANIFEST) != trusted_manifest:
        raise ValueError("Published checksum manifest differs from trusted build evidence.")
    for path, expected in sorted(entries.items()):
        if path in DEPLOYMENT_CONTROL_FILES:
            continue  # Verified in the build; not an HTTP runtime asset.
        content = fetch(path)
        if sha256(content).hexdigest() != expected:
            raise ValueError(f"Published checksum mismatch: {path}")
        if path == "release.json":
            metadata = json.loads(content)
            if (metadata.get("product"), metadata.get("revision"), metadata.get("version"),
                    metadata.get("qualification")) != (PRODUCT, revision, version, "authorized-release"):
                raise ValueError("Published release identity is incorrect.")
        elif path == "index.html" and b"EnergyAtlas" not in content:
            raise ValueError("Published HTML lacks the product identity.")
        elif path == "generated/energy_analytics.json":
            data = json.loads(content)
            if data["metadata"]["synthetic"] is not True or len(data["records"]) != 8:
                raise ValueError("Unexpected published analytical data.")
        elif path == "generated/pilot_geography.geojson" and len(json.loads(content)["features"]) != 4:
            raise ValueError("Unexpected published geography.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--version", required=True)
    args = parser.parse_args()
    manifest = args.manifest.read_bytes()
    parse_manifest(manifest)
    for attempt in range(1, 7):
        try:
            verify(SITE, manifest, args.revision, args.version)
        except (URLError, OSError, ValueError) as exc:
            detail = " ".join([str(exc), *getattr(exc, "__notes__", [])])
            if attempt == 6:
                parser.exit(1, f"Public verification failed: {detail}\n")
            print(f"Public verification attempt {attempt} failed: {detail}", flush=True)
            sleep(10)
        else:
            print(f"Public manifest and all {len(HTTP_PUBLIC) - 1} runtime file checksums verified.")
            break
