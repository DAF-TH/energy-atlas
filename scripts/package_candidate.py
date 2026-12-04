"""Assemble and verify a static Pages tree and deterministic portable candidate."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

if __package__:
    from .prepare_runtime import ROOT, approved_manifest, verify_dependencies
    from .release_files import MANIFEST, NOTICES, PRODUCT, PUBLIC, WEB
else:
    from prepare_runtime import ROOT, approved_manifest, verify_dependencies
    from release_files import MANIFEST, NOTICES, PRODUCT, PUBLIC, WEB

ZIP_NAME = "energyatlas-v1.0.0-rc-demo.zip"
OFFICIAL_ZIP_NAME = "energyatlas-v1.0.0-demo.zip"
VERSION = "1.0.0"


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def official_authorization(revision, release_version, approved_revision, qualification):
    if approved_revision != revision:
        raise ValueError("Official packaging requires HEAD to match the authorized full revision.")
    if git("status", "--porcelain", "--untracked-files=no"):
        raise ValueError("Official packaging requires a clean tracked checkout.")
    tag = f"refs/tags/v{release_version}"
    try:
        tag_type = git("cat-file", "-t", tag).strip()
        tag_commit = git("rev-parse", "--verify", f"{tag}^{{commit}}").decode().strip()
    except subprocess.CalledProcessError as exc:
        raise ValueError("Official packaging requires an annotated version tag.") from exc
    if tag_type != b"tag" or tag_commit != revision:
        raise ValueError("The annotated version tag must identify the authorized revision.")
    expected = {
        "head_sha": revision, "head_branch": "main", "event": "push", "status": "completed",
        "conclusion": "success", "path": ".github/workflows/ci.yml",
    }
    if (not isinstance(qualification, dict) or
            any(qualification.get(key) != value for key, value in expected.items()) or
            (qualification.get("head_repository") or {}).get("full_name") != "DAF-TH/energy-atlas" or
            type(qualification.get("id")) is not int or qualification["id"] <= 0):
        raise ValueError("Expected successful main-push qualification for the authorized revision.")
    notice = (ROOT / "RIGHTS_NOTICE.txt").read_text(encoding="utf-8")
    if ("Rights-holder status: Confirmed." not in notice.splitlines() or "Pending confirmation" in notice or
            not re.search(r"^Copyright © 2026 [^\[\]<>\r\n]+\. All rights reserved\.$", notice, re.MULTILINE)):
        raise ValueError("Official packaging requires Product Owner confirmation of the legal rights holder.")
    return {"tag": f"v{release_version}", "qualification_run_id": qualification["id"]}


def read_source(path, revision=None):
    source = ROOT / path
    if source.is_symlink() or not source.is_file():
        raise ValueError(f"Invalid runtime source: {path}")
    content = source.read_bytes()
    if revision:
        try:
            approved = git("cat-file", "blob", f"{revision}:{path}")
        except subprocess.CalledProcessError as exc:
            raise ValueError(f"Runtime source is not tracked at the authorized revision: {path}") from exc
        if content != approved:
            raise ValueError(f"Runtime source differs from the authorized Git blob: {path}")
    return content


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def checksums(directory, paths):
    return "".join(f"{digest(directory / name)}  {name}\n" for name in sorted(paths))


def verify_public(directory):
    entries = list(directory.rglob("*"))
    if any(path.is_symlink() for path in entries):
        raise ValueError("Candidate contains a symlink.")
    actual = {path.relative_to(directory).as_posix() for path in entries if path.is_file()}
    if actual != PUBLIC:
        raise ValueError(f"Candidate allowlist mismatch. Extra: {actual - PUBLIC}. Missing: {PUBLIC - actual}.")
    approved_manifest(directory / "generated")
    if (directory / MANIFEST).read_bytes() != checksums(directory, PUBLIC - {MANIFEST}).encode():
        raise ValueError("Candidate checksums do not match.")


def package(output, release_version, *, official=False, approved_revision=None, qualification=None):
    verify_dependencies()
    if release_version != VERSION:
        raise ValueError("This checkpoint qualifies product version 1.0.0 only.")
    approved = approved_manifest(ROOT / "web/generated")
    revision = git("rev-parse", "HEAD").decode().strip()
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Expected a full Git revision.")
    authorization = official_authorization(revision, release_version, approved_revision, qualification) if official else None
    dirty = bool(git("status", "--porcelain", "--untracked-files=no"))
    tracked = set(git("ls-files", "-z").decode().split("\0"))
    untracked = sorted(({f"web/{name}" for name in WEB if not name.startswith("generated/")} |
                        set(NOTICES)) - tracked)
    files = {
        name: read_source(f"web/{name}", revision if official and not name.startswith("generated/") else None)
        for name in WEB
    }
    files.update({name: read_source(name, revision if official else None) for name in NOTICES})
    public = output / "web"
    public.mkdir(parents=True)
    for name, content in sorted(files.items()):
        target = public / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    (public / ".nojekyll").touch()
    metadata = {
        "product": PRODUCT, "version": release_version,
        "revision": revision, "qualification": "authorized-release" if official else "release-candidate",
        "tracked_source_dirty": dirty, "untracked_runtime_inputs": untracked,
        "census": json.loads(read_source("sources/census/princeton-zcta-2020.json", revision if official else None)),
        "dependencies": {
            "leaflet": "1.9.4",
            **{line.split("==")[0]: version(line.split("==")[0]) for line in
               read_source("requirements.txt", revision if official else None).decode().splitlines() if "==" in line and not line.startswith("#")},
        },
        "runtime_data": approved, "runtime_files": sorted(WEB | set(NOTICES)),
    }
    if authorization:
        metadata["authorization"] = authorization
    (public / "release.json").write_bytes((json.dumps(metadata, indent=2) + "\n").encode())
    (public / MANIFEST).write_bytes(checksums(public, PUBLIC - {MANIFEST}).encode())
    verify_public(public)
    label = "official evaluation demo" if official else "release candidate"
    instructions = (f"EnergyAtlas v{release_version} {label}\n\n"
                    "From this extracted directory, run:\n"
                    "  python -m http.server 3000 --bind 127.0.0.1 --directory web\n"
                    "Open http://127.0.0.1:3000/. No data preparation is needed.\n"
                    "Synthetic billing data. Context tiles need network access.\n"
                    "See web/RIGHTS_NOTICE.txt for evaluation terms.\n")
    archive = output / (OFFICIAL_ZIP_NAME if official else ZIP_NAME)
    with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=9) as bundle:
        files = {f"web/{name}": (public / name).read_bytes() for name in PUBLIC}
        files["STARTUP.txt"] = instructions.encode()
        files["SHA256SUMS.txt"] = "".join(
            f"{sha256(raw).hexdigest()}  {name}\n" for name, raw in sorted(files.items())
        ).encode()
        for name, raw in sorted(files.items()):
            info = ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            bundle.writestr(info, raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    (output / f"{archive.name}.sha256").write_bytes(f"{digest(archive)}  {archive.name}\n".encode())
    print(f"{archive}: {digest(archive)}")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True, help="New output directory")
    cli.add_argument("--version", default="1.0.0")
    cli.add_argument("--official", action="store_true", help="Assemble an authorized official demo without publishing it")
    cli.add_argument("--approved-revision")
    cli.add_argument("--qualification", type=Path, help="GitHub Actions run JSON fetched by the deployment workflow")
    args = cli.parse_args()
    evidence = json.loads(args.qualification.read_text(encoding="utf-8")) if args.qualification else None
    package(args.output, args.version, official=args.official, approved_revision=args.approved_revision,
            qualification=evidence)
