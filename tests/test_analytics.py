from collections import Counter
from datetime import date
from decimal import Decimal
import json
from pathlib import Path

from deltalake import DeltaTable, write_deltalake
import pyarrow as pa
import pytest

from scripts.generate_synthetic_data import SCHEMA, generate
from scripts.process_analytics import process


PILOT = Path(__file__).resolve().parents[1] / "config/pilot.json"
PERIOD = date(2026, 11, 1)
REFERENCE_AREAS = {
    "PROVISIONAL-01": (250, Decimal("209982.39"), Decimal("48158.93")),
    "PROVISIONAL-02": (250, Decimal("241351.73"), Decimal("52038.60")),
    "PROVISIONAL-03": (250, Decimal("181160.19"), Decimal("42955.15")),
    "PROVISIONAL-04": (250, Decimal("279483.78"), Decimal("57271.95")),
}


def totals(records):
    records = list(records)
    return tuple(
        sum(Decimal(record[field]) for record in records)
        for field in ("customer_count", "consumption_kwh", "bill_amount")
    )


def read_export(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def pilot_snapshot(tmp_path_factory):
    source = tmp_path_factory.mktemp("pilot") / "billing"
    generate(PILOT, source)
    return source


def test_pilot_export_reconciles_at_each_filter_grain(pilot_snapshot, tmp_path):
    output = tmp_path / "generated" / "energy_analytics.json"
    assert process(pilot_snapshot, PILOT, output) == 8
    payload = read_export(output)
    assert payload["metadata"] == {
        "schema_version": "1.0", "dataset": "energy_billing", "country": "US",
        "state": "NJ", "currency": "USD", "locale": "en-US",
        "billing_period": "2026-11-01", "synthetic": True, "geographic_status": "provisional",
    }
    records = payload["records"]
    assert len(records) == 8
    assert totals(records) == (1000, Decimal("911978.09"), Decimal("200424.63"))
    rows = DeltaTable(pilot_snapshot).to_pyarrow_table(engine="datafusion").to_pylist()
    assert sum(record["customer_count"] for record in records) == len({r["customer_id"] for r in rows})
    for area, expected in REFERENCE_AREAS.items():
        assert totals(r for r in records if r["postal_code"] == area) == expected
    for segment, count in {"RESIDENTIAL": 850, "COMMERCIAL": 150, "INDUSTRIAL": 0}.items():
        matching = [row for row in rows if row["customer_segment"] == segment]
        assert totals(r for r in records if r["customer_segment"] == segment) == (
            count, sum(r["consumption_kwh"] for r in matching), sum(r["bill_amount"] for r in matching),
        )
    keys = [(record["postal_code"], record["customer_segment"]) for record in records]
    assert keys == sorted(set(keys))
    for record, (area, segment) in zip(records, keys, strict=True):
        matching = [r for r in rows if r["postal_code"] == area and r["customer_segment"] == segment]
        energy = sum(r["consumption_kwh"] for r in matching)
        assert record == {
            "postal_code": area,
            "customer_segment": segment,
            "customer_count": len({r["customer_id"] for r in matching}),
            "consumption_kwh": format(energy, ".2f"),
            "bill_amount": format(sum(r["bill_amount"] for r in matching), ".2f"),
            "known_avoidable_cost": format(
                sum(r["consumption_kwh"] * r["avoidable_rate_per_kwh"] for r in matching), ".6f"
            ),
            "rated_consumption_kwh": format(energy, ".2f"),
            "unrated_consumption_kwh": "0.00",
            "missing_rate_customer_count": 0,
        }
    assert "customer_id" not in output.read_text()
    assert "SYN-" not in output.read_text()
    previous = output.read_bytes()
    process(pilot_snapshot, PILOT, output)
    assert output.read_bytes() == previous


def fixture_row(customer_id, consumption="1.01", rate="0.1234", **overrides):
    return {
        "customer_id": customer_id,
        "postal_code": "00123",
        "customer_segment": "RESIDENTIAL",
        "billing_period": PERIOD,
        "consumption_kwh": Decimal(consumption),
        "bill_amount": Decimal("10.00"),
        "currency": "USD",
        "avoidable_rate_per_kwh": None if rate is None else Decimal(rate),
    } | overrides


def write_fixture(tmp_path, rows, *, schema=SCHEMA, expected=None):
    source = tmp_path / "billing"
    write_deltalake(source, pa.Table.from_pylist(rows, schema=schema))
    counts = dict(Counter(row["customer_segment"] for row in rows)) if expected is None else expected
    config = read_export(PILOT)
    config["postal_areas"] = {"00123": counts}
    config["expected_customers"] = dict.fromkeys(("RESIDENTIAL", "COMMERCIAL", "INDUSTRIAL"), 0) | counts
    config_path = tmp_path / "pilot.json"
    config_path.write_text(json.dumps(config), encoding="utf-8")
    return source, config_path


def test_mixed_rate_coverage_and_exact_cost(tmp_path):
    rows = [
        fixture_row("A"),
        fixture_row("B", "2.02", "0.4321"),
        fixture_row("C", "3.00", "0.0000"),
        fixture_row("D", "4.00", None),
        fixture_row("E", "0", None, customer_segment="INDUSTRIAL"),
    ]
    source, config = write_fixture(tmp_path, rows)
    output = tmp_path / "analytics.json"
    assert process(source, config, output) == 2
    industrial, residential = read_export(output)["records"]
    assert residential["postal_code"] == "00123"
    assert residential["customer_count"] == 4
    assert residential["consumption_kwh"] == "10.03"
    assert residential["rated_consumption_kwh"] == "6.03"
    assert residential["unrated_consumption_kwh"] == "4.00"
    assert residential["missing_rate_customer_count"] == 1
    assert residential["known_avoidable_cost"] == "0.997476"
    assert industrial["consumption_kwh"] == industrial["unrated_consumption_kwh"] == "0.00"
    assert industrial["known_avoidable_cost"] == "0.000000"
    assert industrial["missing_rate_customer_count"] == 1


def test_scenario_inputs_keep_fractional_cents(tmp_path):
    source, config = write_fixture(tmp_path, [fixture_row("A"), fixture_row("B", "2.02", "0.4321")])
    output = tmp_path / "analytics.json"
    process(source, config, output)
    row, = read_export(output)["records"]
    energy = Decimal(row["consumption_kwh"])
    cost = Decimal(row["known_avoidable_cost"])
    billed = Decimal(row["bill_amount"])
    fraction = Decimal("0.30")
    assert Decimal(row["unrated_consumption_kwh"]) == 0
    # Reference arithmetic for Stage 05 using the Stage 02 export.
    assert energy * fraction == Decimal("0.909")
    assert energy - energy * fraction == Decimal("2.121")
    assert cost * fraction == Decimal("0.2992428")
    assert billed - cost * fraction == Decimal("19.7007572")


@pytest.mark.parametrize(("changes", "message"), [
    ({"currency": "BRL"}, "unexpected currency"),
    ({"billing_period": date(2026, 12, 1)}, "unexpected billing_period"),
    ({"customer_id": "  "}, "empty customer_id"),
    ({"customer_segment": "UNKNOWN"}, "unsupported customer_segment"),
    ({"postal_code": "01234"}, "unconfigured postal_code"),
    ({"consumption_kwh": Decimal("-1")}, "negative consumption_kwh"),
    ({"bill_amount": Decimal("-1")}, "negative bill_amount"),
    ({"avoidable_rate_per_kwh": Decimal("-1")}, "negative avoidable_rate"),
    ({"customer_id": "A"}, "Duplicate customer-period"),
])
def test_invalid_rows_preserve_existing_export(tmp_path, changes, message):
    source, config = write_fixture(tmp_path, [fixture_row("A")])
    output = tmp_path / "analytics.json"
    process(source, config, output)
    previous = output.read_bytes()
    write_deltalake(source, pa.Table.from_pylist([fixture_row("B") | changes], schema=SCHEMA), mode="append")
    with pytest.raises(ValueError, match=message):
        process(source, config, output)
    assert output.read_bytes() == previous


@pytest.mark.parametrize(("rows", "schema", "message"), [
    ([], SCHEMA, "empty"),
    ([fixture_row("A")], SCHEMA.remove(7), "Missing required source column"),
    ([fixture_row("A", postal_code=123)], SCHEMA.set(1, pa.field("postal_code", pa.int32())), "must be string"),
    ([fixture_row("A", consumption_kwh=float("nan"))],
     SCHEMA.set(4, pa.field("consumption_kwh", pa.float64())), "must be decimal"),
])
def test_invalid_source_contract_rejected(tmp_path, rows, schema, message):
    source, config = write_fixture(tmp_path, rows, schema=schema)
    output = tmp_path / "analytics.json"
    with pytest.raises(ValueError, match=message):
        process(source, config, output)
    assert not output.exists()


def test_wrong_distribution_is_rejected(tmp_path):
    source, config = write_fixture(tmp_path, [fixture_row("A")], expected={"RESIDENTIAL": 2})
    with pytest.raises(ValueError, match="expected 2, found 1"):
        process(source, config, tmp_path / "analytics.json")


def test_snapshot_excludes_removed_data(tmp_path):
    source, config = write_fixture(tmp_path, [fixture_row("A")])
    delta = DeltaTable(source)
    delta.delete("customer_id = 'A'")
    write_deltalake(source, pa.Table.from_pylist([fixture_row("B", "5.00")], schema=SCHEMA), mode="append")
    assert len(list(source.glob("*.parquet"))) == 2
    output = tmp_path / "analytics.json"
    process(source, config, output)
    assert totals(read_export(output)["records"]) == (1, Decimal("5.00"), Decimal("10.00"))
