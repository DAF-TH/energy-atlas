"""Assemble and verify a static Pages tree and deterministic portable candidate."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import re
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from prepare_runtime import APPROVED, ROOT, approved_manifest, verify_dependencies

APP = ("index.html", "atlas.css", "atlas.mjs", "atlas-data.mjs")
VENDOR = (
    "LICENSE", "leaflet.css", "leaflet.js", "images/layers.png", "images/layers-2x.png",
    "images/marker-icon.png", "images/marker-icon-2x.png", "images/marker-shadow.png",
)
WEB = set(APP) | {f"vendor/leaflet/{name}" for name in VENDOR} | {f"generated/{name}" for name in APPROVED}
PUBLIC = WEB | {".nojekyll", "THIRD_PARTY_NOTICES.md", "release.json", "SHA256SUMS.txt"}
ZIP_NAME = "energyatlas-v1.0.0-rc-demo.zip"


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
    if (directory / "SHA256SUMS.txt").read_text() != checksums(directory, PUBLIC - {"SHA256SUMS.txt"}):
        raise ValueError("Candidate checksums do not match.")


def package(output, release_version, production=False):
    verify_dependencies()
    if release_version != "1.0.0":
        raise ValueError("This checkpoint qualifies product version 1.0.0 only.")
    approved = approved_manifest(ROOT / "web/generated")
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise ValueError("Expected a full Git revision.")
    public = output / "web"
    public.mkdir(parents=True)
    for name in sorted(WEB):
        source = ROOT / "web" / name
        if source.is_symlink() or not source.is_file():
            raise ValueError(f"Invalid runtime source: {name}")
        target = public / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
    (public / ".nojekyll").touch()
    (public / "THIRD_PARTY_NOTICES.md").write_bytes((ROOT / "THIRD_PARTY_NOTICES.md").read_bytes())
    metadata = {
        "product": "EnergyAtlas — Princeton Edition", "version": release_version,
        "revision": revision, "qualification": "authorized-deployment" if production else "release-candidate",
        "census": json.loads((ROOT / "sources/census/princeton-zcta-2020.json").read_text()),
        "dependencies": {
            "leaflet": "1.9.4",
            **{line.split("==")[0]: version(line.split("==")[0]) for line in
               (ROOT / "requirements.txt").read_text().splitlines() if "==" in line and not line.startswith("#")},
        },
        "runtime_data": approved, "runtime_files": sorted(WEB),
    }
    (public / "release.json").write_bytes((json.dumps(metadata, indent=2) + "\n").encode())
    (public / "SHA256SUMS.txt").write_bytes(checksums(public, PUBLIC - {"SHA256SUMS.txt"}).encode())
    verify_public(public)
    if production:
        print(f"Verified Pages artifact at {public}")
        return
    instructions = ("EnergyAtlas v1.0.0 release candidate\n\n"
                    "From this extracted directory, run:\n"
                    "  python -m http.server 3000 --bind 127.0.0.1 --directory web\n"
                    "Open http://127.0.0.1:3000/. No data preparation is needed.\n"
                    "Synthetic billing data. Context tiles need network access.\n")
    archive = output / ZIP_NAME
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
    (output / f"{ZIP_NAME}.sha256").write_bytes(f"{digest(archive)}  {ZIP_NAME}\n".encode())
    print(f"{archive}: {digest(archive)}")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--output", type=Path, required=True, help="New output directory")
    cli.add_argument("--version", default="1.0.0")
    cli.add_argument("--production", action="store_true", help="Mark the web tree for the authorized deployment workflow")
    args = cli.parse_args()
    package(args.output, args.version, args.production)
