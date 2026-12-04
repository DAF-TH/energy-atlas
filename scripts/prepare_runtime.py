"""Reproduce the approved runtime data without replacing an existing Delta table."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

if __package__:
    from .generate_synthetic_data import generate
    from .prepare_geography import prepare
    from .process_analytics import process
else:
    from generate_synthetic_data import generate
    from prepare_geography import prepare
    from process_analytics import process

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "sources/census/princeton-zcta-2020.geojson"
APPROVED = {
    "pilot_geography.geojson": (54348, "cd6634ea3aa5b25a36790bd0bd8f14002b1f74302996819517e6d257a765b0fb"),
    "pilot_geography_metadata.json": (1214, "736a003e8a2f47677588fcbfae2228570556aad59a853974cdc4b4fc1ce43771"),
    "energy_analytics.json": (3102, "01df142a08fc15435b129e14debc4ece3b2b3cd50519fac22d894b5b17d0e756"),
}


def approved_manifest(directory):
    result = {}
    for name, expected in APPROVED.items():
        raw = (directory / name).read_bytes()
        actual = len(raw), sha256(raw).hexdigest()
        if actual != expected:
            raise ValueError(f"{name} differs from the approved baseline: {actual}")
        result[name] = {"bytes": actual[0], "sha256": actual[1]}
    return result


def verify_dependencies():
    if sys.version_info[:2] != (3, 12):
        raise ValueError("Use Python 3.12 with the pinned requirements.")
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        if "==" in line and not line.startswith("#"):
            package, expected = line.split("==")
            if version(package) != expected:
                raise ValueError(f"Expected {package}=={expected}, got {version(package)}")


def prepare_runtime(delta, output):
    verify_dependencies()
    provenance = json.loads(SOURCE.with_suffix(".json").read_text(encoding="utf-8"))
    raw = SOURCE.read_bytes()
    if (len(raw), sha256(raw).hexdigest()) != (provenance["bytes"], provenance["sha256"]):
        raise ValueError("Approved Census snapshot checksum or size mismatch.")
    config = ROOT / "config/pilot.json"
    labels = json.loads((ROOT / "config/princeton-zcta-labels.json").read_text(encoding="utf-8"))
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".runtime-", dir=output.parent) as temp:
        stage = Path(temp)
        metrics = prepare(SOURCE, labels, provenance["zip_field"], provenance["source"], provenance["vintage"],
                          stage / "pilot_geography.geojson", provenance["tolerance_m"], provenance["sha256"])
        metadata = metrics | {key: provenance[key] for key in
                              ("publisher", "dataset", "vintage", "retrieval_date_utc", "output_crs", "source")}
        (stage / "pilot_geography_metadata.json").write_bytes((json.dumps(metadata, indent=2) + "\n").encode())
        if not delta.exists():
            delta.parent.mkdir(parents=True, exist_ok=True)
            generate(config, delta)
        process(delta, config, stage / "energy_analytics.json")
        manifest = approved_manifest(stage)
        output.mkdir(exist_ok=True)
        for name in manifest:
            current = output / name
            if not current.is_file() or current.read_bytes() != (stage / name).read_bytes():
                (stage / name).replace(current)
    return manifest


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("--delta", type=Path, default=ROOT / "data/energy_billing")
    cli.add_argument("--output", type=Path, default=ROOT / "web/generated")
    args = cli.parse_args()
    print(json.dumps(prepare_runtime(args.delta, args.output), indent=2))
