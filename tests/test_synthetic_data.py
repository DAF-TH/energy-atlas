from collections import Counter
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
import json
from pathlib import Path

from deltalake import DeltaTable
import pyarrow as pa
import pytest

from scripts.generate_synthetic_data import SEGMENTS, generate


CONFIG = Path(__file__).resolve().parents[1] / "config/pilot.json"
DISTRIBUTION = {
    "PROVISIONAL-01": (230, 20),
    "PROVISIONAL-02": (200, 50),
    "PROVISIONAL-03": (245, 5),
    "PROVISIONAL-04": (175, 75),
}
BILLING_PROFILES = {
    "RESIDENTIAL": (150, 2000, Decimal("0.2200"), Decimal("15.00")),
    "COMMERCIAL": (500, 6000, Decimal("0.1600"), Decimal("35.00")),
}


def read_table(path):
    return DeltaTable(path).to_pyarrow_table(engine="datafusion")


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    output = tmp_path_factory.mktemp("billing") / "energy_billing"
    assert generate(CONFIG, output) == 1000
    return output


def test_delta_schema_and_read_back(generated):
    assert list((generated / "_delta_log").glob("*.json"))
    assert list(generated.glob("*.parquet"))
    table = read_table(generated)
    expected = pa.schema([
        pa.field("customer_id", pa.string(), nullable=False),
        pa.field("postal_code", pa.string(), nullable=False),
        pa.field("customer_segment", pa.string(), nullable=False),
        pa.field("billing_period", pa.date32(), nullable=False),
        pa.field("consumption_kwh", pa.decimal128(12, 2), nullable=False),
        pa.field("bill_amount", pa.decimal128(12, 2), nullable=False),
        pa.field("currency", pa.string(), nullable=False),
        pa.field("avoidable_rate_per_kwh", pa.decimal128(10, 4)),
    ])
    assert pa.schema(DeltaTable(generated).schema().to_arrow()) == expected
    assert table.cast(expected).schema == expected
    assert table.num_rows == 1000


def test_population_and_billing(generated):
    rows = read_table(generated).to_pylist()
    assert len({(row["customer_id"], row["billing_period"]) for row in rows}) == 1000
    assert set(SEGMENTS) == {"RESIDENTIAL", "COMMERCIAL", "INDUSTRIAL"}
    assert Counter(row["customer_segment"] for row in rows) == {
        "RESIDENTIAL": 850, "COMMERCIAL": 150,
    }
    expected_counts = {
        (area, segment): count
        for area, counts in DISTRIBUTION.items()
        for segment, count in zip(BILLING_PROFILES, counts, strict=True)
    }
    assert Counter((row["postal_code"], row["customer_segment"]) for row in rows) == expected_counts

    for row in rows:
        assert row["customer_id"].startswith("SYN-")
        assert row["billing_period"] == date(2026, 11, 1)
        assert row["currency"] == "USD"
        lower, upper, rate, fixed = BILLING_PROFILES[row["customer_segment"]]
        consumption = row["consumption_kwh"]
        assert lower <= consumption <= upper
        assert row["avoidable_rate_per_kwh"] == rate
        bill = row["bill_amount"]
        assert bill >= 0
        assert bill == (consumption * rate + fixed).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def test_regeneration_is_logically_identical(generated, tmp_path):
    second = tmp_path / "second"
    assert generate(CONFIG, second) == 1000
    def by_customer(row):
        return row["customer_id"]

    assert sorted(read_table(generated).to_pylist(), key=by_customer) == sorted(
        read_table(second).to_pylist(), key=by_customer
    )


def test_postal_codes_are_configurable_and_keep_leading_zeros(tmp_path):
    config = json.loads(CONFIG.read_text())
    config["postal_areas"]["00123"] = config["postal_areas"].pop("PROVISIONAL-01")
    source = tmp_path / "pilot.json"
    source.write_text(json.dumps(config))
    output = tmp_path / "billing"
    generate(source, output)
    assert Counter(read_table(output)["postal_code"].to_pylist())["00123"] == 250


@pytest.mark.parametrize(("section", "field", "value", "message"), [
    ("expected_customers", "RESIDENTIAL", 849, "reconcile"),
    ("expected_customers", "INDUSTRIAL", 1, "zero Industrial"),
    ("postal_areas", "PROVISIONAL-01", {"UNKNOWN": 250}, "supported segment"),
    ("postal_areas", "PROVISIONAL-01", {"RESIDENTIAL": -1}, "nonnegative integers"),
    ("profiles.RESIDENTIAL", "median_kwh", "2100", "min_kwh < median_kwh"),
    ("profiles.COMMERCIAL", "avoidable_rate_per_kwh", "0.12345", "decimal scale"),
    ("profiles.COMMERCIAL", "log_sigma", 0, "log_sigma"),
    ("", "billing_period", "2026-11-20", "month start"),
    ("", "currency", "usd", "currency"),
    ("", "seed", True, "seed"),
])
def test_rejects_invalid_configuration(tmp_path, section, field, value, message):
    config = json.loads(CONFIG.read_text())
    target = config
    if section:
        for key in section.split("."):
            target = target[key]
    target[field] = value
    source = tmp_path / "invalid.json"
    source.write_text(json.dumps(config))
    output = tmp_path / "billing"

    with pytest.raises(ValueError, match=message):
        generate(source, output)
    assert not output.exists()


def test_existing_output_is_preserved(tmp_path):
    output = tmp_path / "existing"
    output.mkdir()
    existing = output / "keep.txt"
    existing.write_text("existing data")

    with pytest.raises(FileExistsError):
        generate(CONFIG, output)
    assert list(output.iterdir()) == [existing]
    assert existing.read_text() == "existing data"
