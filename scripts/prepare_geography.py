"""Prepare four verified Princeton-area ZCTAs from a local WGS84 GeoJSON extract."""

import argparse
from hashlib import sha256
from itertools import combinations
import json
from math import pi
from pathlib import Path
import tempfile

from pyproj import Transformer
from shapely import (
    GEOSException, coverage_is_valid, coverage_simplify, get_coordinates,
    get_num_coordinates, orient_polygons, union_all,
)
from shapely.geometry import mapping, shape
from shapely.ops import transform


def adjacency(polygons):
    neighbors = {zip_code: [] for zip_code in polygons}
    for left, right in combinations(polygons, 2):
        if polygons[left].boundary.intersection(polygons[right].boundary).length > 0:
            neighbors[left].append(right)
            neighbors[right].append(left)
    reached = set()
    pending = [next(iter(polygons))]
    while pending:
        code = pending.pop()
        if code not in reached:
            reached.add(code)
            pending.extend(neighbors[code])
    if reached != set(polygons):
        raise ValueError("Selected ZCTAs must connect through shared boundary segments")
    return neighbors


def validate_polygons(polygons):
    for code, polygon in polygons.items():
        if polygon.geom_type not in ("Polygon", "MultiPolygon") or polygon.is_empty or not polygon.is_valid:
            raise ValueError(f"{code} must have a nonempty valid Polygon or MultiPolygon")
    if not coverage_is_valid(list(polygons.values())):
        raise ValueError("Selected ZCTAs overlap or have inconsistent shared edges")


def prepare(source, labels, zip_field, source_url, vintage, output, tolerance=15, expected_sha256=None):
    if len(labels) != 4 or any(
        len(code) != 5 or not code.isascii() or not code.isdigit() or not label.strip()
        for code, label in labels.items()
    ):
        raise ValueError("Supply exactly four distinct five-character ZIP strings and labels")
    if not 0 <= tolerance <= 30:
        raise ValueError("Simplification tolerance must be between 0 and 30 meters")
    raw = source.read_bytes()
    digest = sha256(raw).hexdigest()
    if expected_sha256 is not None and digest != expected_sha256:
        raise ValueError(f"Geographic source SHA-256 mismatch: {digest}")
    collection = json.loads(raw)
    if collection.get("type") != "FeatureCollection" or "crs" in collection:
        raise ValueError("Source must be an RFC 7946 WGS84 FeatureCollection")
    polygons = {}
    for feature in collection["features"]:
        code = feature["properties"][zip_field]
        if code in labels:
            if code in polygons:
                raise ValueError(f"Duplicate source feature for {code}")
            polygons[code] = shape(feature["geometry"])
    if missing := labels.keys() - polygons.keys():
        raise ValueError(f"Missing selected ZCTAs: {', '.join(sorted(missing))}")
    validate_polygons(polygons)
    for code, polygon in polygons.items():
        # Regional sanity check catches swapped axes and accidental projected coordinates.
        if polygon.has_z or not all(
            -75.7 <= lon <= -73.8 and 38.8 <= lat <= 41.5
            for lon, lat in get_coordinates(polygon, include_z=False)
        ):
            raise ValueError(f"{code} coordinates are outside the New Jersey region in longitude-latitude order")

    neighbors = adjacency(polygons)
    forward = Transformer.from_crs(4326, 32111, always_xy=True).transform
    inverse = Transformer.from_crs(32111, 4326, always_xy=True).transform
    projected = {code: transform(forward, polygon) for code, polygon in polygons.items()}
    projected_simplified = dict(zip(
        projected, coverage_simplify(list(projected.values()), tolerance), strict=True
    )) if tolerance else projected
    validate_polygons(projected_simplified)
    area_changes = {
        code: projected[code].symmetric_difference(polygon).area / projected[code].area
        for code, polygon in projected_simplified.items()
    }
    if any(change > 0.01 for change in area_changes.values()):
        raise ValueError("Simplification changed more than 1% of a selected ZCTA area")
    simplified = {code: transform(inverse, polygon) for code, polygon in projected_simplified.items()}
    validate_polygons(simplified)
    if adjacency(simplified) != neighbors:
        raise ValueError("Simplification changed ZCTA adjacency")

    features = [{
        "type": "Feature",
        "properties": {
            "postal_code": code,
            "label": labels[code],
            "boundary_type": "census_zcta",
            "source": source_url,
            "vintage": vintage,
        },
        "geometry": mapping(orient_polygons(simplified[code])),
    } for code in sorted(labels)]
    encoded = (json.dumps({"type": "FeatureCollection", "features": features}, separators=(",", ":"),
                          allow_nan=False) + "\n").encode("utf-8")
    if len(encoded) > 150_000:
        raise ValueError(f"GeoJSON is {len(encoded)} bytes, over the 150,000-byte budget")
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(encoded)
        temporary.replace(output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    territory = union_all(list(projected_simplified.values()))
    return {
        "territory_area_km2": territory.area / 1_000_000,
        "territory_compactness": 4 * pi * territory.area / territory.length**2,
        "source_sha256": digest,
        "bounds": list(union_all(list(simplified.values())).bounds),
        "neighbors": neighbors,
        "source_vertices": sum(int(get_num_coordinates(polygon)) for polygon in polygons.values()),
        "simplified_vertices": sum(int(get_num_coordinates(polygon)) for polygon in simplified.values()),
        "area_change_fraction": area_changes,
        "bytes": len(encoded),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--sha256", required=True, help="Approved source checksum")
    parser.add_argument("--labels", type=Path, required=True, help="JSON object from ZIP strings to labels")
    parser.add_argument("--zip-field", required=True, help="ZIP property in the source features")
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--vintage", required=True)
    parser.add_argument("--output", type=Path, default=Path("web/generated/pilot_geography.geojson"))
    parser.add_argument("--tolerance", type=float, default=15, help="Simplification tolerance in meters")
    args = parser.parse_args()
    try:
        labels = json.loads(args.labels.read_text(encoding="utf-8"))
        report = prepare(args.source, labels, args.zip_field, args.source_url, args.vintage,
                         args.output, args.tolerance, args.sha256)
    except (ValueError, ArithmeticError, AttributeError, KeyError, TypeError, OSError, GEOSException) as exc:
        parser.exit(1, f"Geographic preparation failed: {exc}\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
