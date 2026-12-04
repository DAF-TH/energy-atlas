"""Validate a local billing snapshot and export browser-safe analytical aggregates."""

import argparse
from datetime import date
import json
import os
from pathlib import Path
import tempfile

from deltalake import DeltaTable
from deltalake.exceptions import DeltaError
import duckdb
import pyarrow as pa

if __package__:
    from .generate_synthetic_data import SCHEMA, SEGMENTS, read_counts
else:
    from generate_synthetic_data import SCHEMA, SEGMENTS, read_counts


def read_snapshot(source):
    delta = DeltaTable(source)
    stored_schema = pa.schema(delta.schema().to_arrow())
    for field in SCHEMA:
        index = stored_schema.get_field_index(field.name)
        if index == -1:
            raise ValueError(f"Missing required source column: {field.name}")
        actual = stored_schema[index].type
        if actual != field.type:
            raise ValueError(f"Source column {field.name} must be {field.type}, found {actual}")

    snapshot = delta.to_pyarrow_table(engine="datafusion", columns=SCHEMA.names)
    # DataFusion can return Arrow string views. Restore the source contract types.
    return snapshot.cast(pa.schema([pa.field(field.name, field.type) for field in SCHEMA]))


def validate_rows(db, period, currency, areas):
    checks = {
        "empty customer_id": "customer_id IS NULL OR trim(customer_id) = ''",
        "unsupported customer_segment": "customer_segment IS NULL OR customer_segment NOT IN (SELECT unnest($segments))",
        "unconfigured postal_code": "postal_code IS NULL OR postal_code NOT IN (SELECT unnest($areas))",
        "unexpected billing_period": "billing_period IS DISTINCT FROM $period",
        "unexpected currency": "currency IS DISTINCT FROM $currency",
        "missing or negative consumption_kwh": "consumption_kwh IS NULL OR consumption_kwh < 0",
        "missing or negative bill_amount": "bill_amount IS NULL OR bill_amount < 0",
        "negative avoidable_rate_per_kwh": "avoidable_rate_per_kwh < 0",
    }
    counts_sql = ", ".join(f"count(*) FILTER (WHERE {condition})" for condition in checks.values())
    total, *violations = db.execute(
        f"SELECT count(*), {counts_sql} FROM billing",
        {"segments": list(SEGMENTS), "areas": list(areas), "period": period, "currency": currency},
    ).fetchone()
    if not total:
        raise ValueError("Source snapshot is empty")
    failures = [f"{label} ({count} rows)" for label, count in zip(checks, violations) if count]
    if failures:
        raise ValueError(f"Source must match {period} and {currency}: " + ", ".join(failures))
    duplicate = db.execute("""
        SELECT 1 FROM billing
        GROUP BY customer_id, billing_period HAVING count(*) > 1 LIMIT 1
    """).fetchone()
    if duplicate:
        raise ValueError("Duplicate customer-period records in source snapshot")


def aggregate(db):
    result = db.execute("""
        SELECT
            postal_code,
            customer_segment,
            count(*) AS customer_count,
            sum(consumption_kwh) AS consumption_kwh,
            sum(bill_amount) AS bill_amount,
            coalesce(sum(consumption_kwh * avoidable_rate_per_kwh), 0) AS known_avoidable_cost,
            coalesce(sum(consumption_kwh) FILTER (WHERE avoidable_rate_per_kwh IS NOT NULL), 0)
                AS rated_consumption_kwh,
            coalesce(sum(consumption_kwh) FILTER (WHERE avoidable_rate_per_kwh IS NULL), 0)
                AS unrated_consumption_kwh,
            count(*) FILTER (WHERE avoidable_rate_per_kwh IS NULL) AS missing_rate_customer_count
        FROM billing
        GROUP BY postal_code, customer_segment
        ORDER BY postal_code, customer_segment
    """)
    columns = [column[0] for column in result.description]
    return [dict(zip(columns, row, strict=True)) for row in result.fetchall()]


def validate_distribution(records, config):
    expected = {
        (postal_code, segment): count
        for postal_code, counts in config["postal_areas"].items()
        for segment, count in read_counts(counts, SEGMENTS).items()
        if count
    }
    actual = {(row["postal_code"], row["customer_segment"]): row["customer_count"] for row in records}
    for postal_code, segment in sorted(expected.keys() | actual.keys()):
        key = (postal_code, segment)
        if expected.get(key, 0) != actual.get(key, 0):
            raise ValueError(
                f"Customer distribution for {postal_code}/{segment}: "
                f"expected {expected.get(key, 0)}, found {actual.get(key, 0)}"
            )
    for segment, expected_count in read_counts(config["expected_customers"], SEGMENTS).items():
        actual_count = sum(count for (_, group), count in actual.items() if group == segment)
        if actual_count != expected_count:
            raise ValueError(f"Customer population for {segment}: expected {expected_count}, found {actual_count}")
    if set(config["expected_customers"]) != set(SEGMENTS):
        raise ValueError("Expected customer counts must cover all supported segments")


def process(source, config_path, output):
    config = json.loads(config_path.read_text(encoding="utf-8"))
    period = date.fromisoformat(config["billing_period"])
    metadata = {
        "schema_version": "1.0",
        "dataset": "energy_billing",
        "country": config["country"],
        "state": config["state"],
        "currency": config["currency"],
        "locale": config["locale"],
        "billing_period": period.isoformat(),
        "synthetic": True,
        "geographic_status": config.get("geographic_status", "provisional"),
    }
    snapshot = read_snapshot(source)
    with duckdb.connect() as db:
        db.register("billing", snapshot)
        validate_rows(db, period, metadata["currency"], config["postal_areas"])
        records = aggregate(db)
    validate_distribution(records, config)

    # DuckDB returns exact Decimal values. JSON strings preserve them across parsers.
    payload = {"metadata": metadata, "records": records}
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", newline="\n", dir=output.parent, delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(payload, stream, indent=2, default=str, allow_nan=False)
            stream.write("\n")
        os.replace(temporary, output)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return len(records)


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=root / "data/energy_billing")
    parser.add_argument("--config", type=Path, default=root / "config/pilot.json")
    parser.add_argument("--output", type=Path, default=root / "web/generated/energy_analytics.json")
    args = parser.parse_args()
    try:
        count = process(args.source, args.config, args.output)
    except (ValueError, TypeError, KeyError, OSError, DeltaError, duckdb.Error) as exc:
        parser.exit(1, f"Analytical processing failed: {exc}\n")
    print(f"Wrote {count} analytical records to {args.output}")


if __name__ == "__main__":
    main()
