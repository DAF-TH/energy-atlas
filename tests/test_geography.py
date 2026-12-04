from decimal import Decimal
import json
from pathlib import Path

from deltalake import DeltaTable
import pytest
from shapely.geometry import shape

from scripts.generate_synthetic_data import generate
from scripts.prepare_geography import prepare
from scripts.process_analytics import process


PILOT = Path(__file__).resolve().parents[1] / "config/pilot.json"
# Test-only keys and rectangles. These do not represent Census polygons.
LABELS = {code: f"Fixture {code}" for code in ("00004", "00002", "00003", "00001")}


def source_extract(tmp_path, *, invalid=None):
    features = []
    for index, code in enumerate(LABELS):
        x = -74.8 + index * 0.01
        right = -74.8 + (index + 1) * 0.01
        y = 40.3
        if index == 3 and invalid == "disconnected":
            x += 0.1
            right += 0.1
        if index == 3 and invalid == "overlap":
            x -= 0.001
        ring = [(x, y), ((x + right) / 2, y), (right, y), (right, y + 0.01),
                (x, y + 0.01), (x, y)]
        if invalid == "swapped":
            ring = [(lat, lon) for lon, lat in ring]
        features.append({
            "type": "Feature", "properties": {"code": code},
            "geometry": {"type": "Polygon", "coordinates": [ring]},
        })
    if invalid == "missing":
        features.pop()
    source = tmp_path / "source.geojson"
    source.write_text(json.dumps({"type": "FeatureCollection", "features": features}))
    return source


def test_prepares_connected_geojson_with_preserved_edges(tmp_path):
    source = source_extract(tmp_path)
    output = tmp_path / "generated" / "geography.geojson"
    report = prepare(source, LABELS, "code", "fixture", "fixture", output)
    features = json.loads(output.read_text())["features"]
    assert [f["properties"]["postal_code"] for f in features] == sorted(LABELS)
    assert all(shape(f["geometry"]).is_valid for f in features)
    west, south, east, north = report["bounds"]
    assert -75 < west < east < -74
    assert 40 < south < north < 41
    assert report["neighbors"] == {
        "00004": ["00002"], "00002": ["00004", "00003"],
        "00003": ["00002", "00001"], "00001": ["00003"],
    }
    assert report["simplified_vertices"] < report["source_vertices"]
    assert max(report["area_change_fraction"].values()) < 0.01
    assert report["bytes"] == output.stat().st_size < 150_000
    assert len(report["source_sha256"]) == 64
    assert json.loads(json.dumps(report)) == report
    assert features[0]["properties"] == {
        "postal_code": "00001", "label": LABELS["00001"], "boundary_type": "census_zcta",
        "source": "fixture", "vintage": "fixture",
    }


@pytest.mark.parametrize(("invalid", "message"), [
    ("disconnected", "shared boundary segments"),
    ("overlap", "overlap"),
    ("swapped", "longitude-latitude"),
    ("missing", "Missing selected ZCTAs"),
])
def test_invalid_geometry_leaves_output_intact(tmp_path, invalid, message):
    source = source_extract(tmp_path, invalid=invalid)
    output = tmp_path / "geography.geojson"
    output.write_text("previous output")
    with pytest.raises(ValueError, match=message):
        prepare(source, LABELS, "code", "fixture", "fixture", output)
    assert output.read_text() == "previous output"


def test_missing_source(tmp_path):
    with pytest.raises(FileNotFoundError):
        prepare(tmp_path / "absent", LABELS, "code", "fixture", "fixture", tmp_path / "out")


def test_geographic_migration_preserves_all_customer_values(tmp_path):
    legacy = json.loads(PILOT.read_text())
    keys = dict(zip(legacy["postal_generation_order"], LABELS, strict=True))
    updated = legacy | {
        "postal_areas": {keys[old]: counts for old, counts in legacy["postal_areas"].items()},
        "postal_generation_order": list(keys.values()),
        "geographic_status": "census_zcta",
    }
    config = tmp_path / "pilot.json"
    config.write_text(json.dumps(updated))
    old_table = tmp_path / "old_billing"
    new_table = tmp_path / "new_billing"
    assert generate(PILOT, old_table) == generate(config, new_table) == 1000

    def rows(path):
        snapshot = DeltaTable(path).to_pyarrow_table(engine="datafusion").to_pylist()
        return {row["customer_id"]: row for row in snapshot}

    expected = rows(old_table)
    for row in expected.values():
        row["postal_code"] = keys[row["postal_code"]]
    assert rows(new_table) == expected

    original = tmp_path / "original.json"
    migrated = tmp_path / "migrated.json"
    geography = tmp_path / "geography.geojson"
    assert process(old_table, PILOT, original) == process(new_table, config, migrated) == 8
    prepare(source_extract(tmp_path), LABELS, "code", "fixture", "fixture", geography)
    before = json.loads(original.read_text())["records"]
    after = json.loads(migrated.read_text())
    assert after["metadata"]["geographic_status"] == "census_zcta"
    assert sorted(
        (row | {"postal_code": keys[row["postal_code"]]} for row in before),
        key=lambda row: (row["postal_code"], row["customer_segment"]),
    ) == after["records"]
    assert {row["postal_code"] for row in after["records"]} == {
        feature["properties"]["postal_code"] for feature in json.loads(geography.read_text())["features"]
    }
    assert sum(Decimal(row["known_avoidable_cost"]) for row in after["records"]) == Decimal("182424.352400")


def test_checksum_mismatch_preserves_generated_geometry(tmp_path):
    source = source_extract(tmp_path)
    output = tmp_path / "geometry.geojson"
    output.write_text("approved output")
    with pytest.raises(ValueError, match="SHA-256 mismatch"):
        prepare(source, LABELS, "code", "fixture", "fixture", output, expected_sha256="0" * 64)
    assert output.read_text() == "approved output"
