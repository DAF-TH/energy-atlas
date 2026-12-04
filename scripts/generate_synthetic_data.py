"""Generate the Stage 01 synthetic billing table."""

import argparse
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP, localcontext
import json
import math
from pathlib import Path
import random
import re

import pyarrow as pa
from deltalake import write_deltalake


SEGMENTS = ("RESIDENTIAL", "COMMERCIAL", "INDUSTRIAL")
GENERATED_SEGMENTS = SEGMENTS[:2]
AMOUNT = pa.decimal128(12, 2)
RATE = pa.decimal128(10, 4)
CENT = Decimal("0.01")
SCHEMA = pa.schema([
    pa.field("customer_id", pa.string(), nullable=False),
    pa.field("postal_code", pa.string(), nullable=False),
    pa.field("customer_segment", pa.string(), nullable=False),
    pa.field("billing_period", pa.date32(), nullable=False),
    pa.field("consumption_kwh", AMOUNT, nullable=False),
    pa.field("bill_amount", AMOUNT, nullable=False),
    pa.field("currency", pa.string(), nullable=False),
    pa.field("avoidable_rate_per_kwh", RATE),
])
PROFILE_FIELDS = {
    "min_kwh": AMOUNT,
    "median_kwh": AMOUNT,
    "max_kwh": AMOUNT,
    "avoidable_rate_per_kwh": RATE,
    "non_avoidable_charge": AMOUNT,
}


def read_counts(values, allowed_segments):
    if not isinstance(values, dict) or set(values) - set(allowed_segments):
        raise ValueError("Customer counts must use supported segment names")
    if any(type(count) is not int or count < 0 for count in values.values()):
        raise ValueError("Customer counts must be nonnegative integers")
    return Counter(values)


def read_decimal(value, field, arrow_type):
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a decimal string")
    try:
        number = Decimal(value)
    except InvalidOperation as exc:
        raise ValueError(f"{field} must be a decimal string") from exc
    limit = Decimal(10) ** (arrow_type.precision - arrow_type.scale)
    if not number.is_finite() or not 0 <= number < limit:
        raise ValueError(f"{field} is outside its decimal range")
    if number.as_tuple().exponent < -arrow_type.scale:
        raise ValueError(f"{field} exceeds its decimal scale")
    return number


def read_profile(profile):
    values = {
        field: read_decimal(profile[field], field, arrow_type)
        for field, arrow_type in PROFILE_FIELDS.items()
    }
    low, median, high = (values[field] for field in ("min_kwh", "median_kwh", "max_kwh"))
    if not 0 < low < median < high:
        raise ValueError("Consumption must satisfy 0 < min_kwh < median_kwh < max_kwh")
    sigma = profile["log_sigma"]
    if type(sigma) not in (int, float) or not 0 < sigma <= 2:
        raise ValueError("log_sigma must be a number greater than 0 and at most 2")
    values["log_sigma"] = sigma
    if bill_for(high, values) >= Decimal(10) ** (AMOUNT.precision - AMOUNT.scale):
        raise ValueError("Maximum bill exceeds the bill_amount decimal range")
    return values


def load_config(path):
    raw = json.loads(path.read_text(encoding="utf-8"))
    try:
        seed = raw["seed"]
        if type(seed) is not int:
            raise ValueError("seed must be an integer")
        period = date.fromisoformat(raw["billing_period"])
        if period.day != 1 or period.isoformat() != raw["billing_period"]:
            raise ValueError("billing_period must be a month start in YYYY-MM-DD format")
        currency = raw["currency"]
        if not re.fullmatch("[A-Z]{3}", currency):
            raise ValueError("currency must be a three-letter uppercase ISO currency code")
        expected = read_counts(raw["expected_customers"], SEGMENTS)
        if set(expected) != set(SEGMENTS) or expected["INDUSTRIAL"] or not sum(expected.values()):
            raise ValueError("Expected counts must cover all segments with zero Industrial and a positive total")
        areas = raw["postal_areas"]
        if not isinstance(areas, dict) or len(areas) != 4:
            raise ValueError("Configure four postal areas")
        totals = Counter()
        for code, counts in areas.items():
            if not code or code != code.strip():
                raise ValueError("Postal codes must be nonempty strings without outer whitespace")
            area_counts = read_counts(counts, GENERATED_SEGMENTS)
            if not sum(area_counts.values()):
                raise ValueError("Each postal area must have customers")
            totals.update(area_counts)
        if totals != expected:
            raise ValueError("Postal area counts must reconcile with expected customers")
        order = raw.get("postal_generation_order", sorted(areas))
        if not isinstance(order, list) or len(order) != len(areas) or set(order) != set(areas):
            raise ValueError("postal_generation_order must list each configured postal code once")
        areas = {code: areas[code] for code in order}
        profiles = {segment: read_profile(raw["profiles"][segment]) for segment in GENERATED_SEGMENTS}
    except (KeyError, TypeError) as exc:
        raise ValueError(f"Missing or invalid configuration field: {exc}") from exc
    return seed, period, currency, areas, profiles


def bill_for(consumption, profile):
    with localcontext(prec=32):
        return (
            consumption * profile["avoidable_rate_per_kwh"] + profile["non_avoidable_charge"]
        ).quantize(CENT, rounding=ROUND_HALF_UP)


def generate(config_path, output_path):
    seed, period, currency, areas, profiles = load_config(config_path)
    rng = random.Random(seed)
    records = []
    for postal_code, counts in areas.items():
        for segment in GENERATED_SEGMENTS:
            profile = profiles[segment]
            # Clamp in log space before exponentiating, then round to hundredths.
            low = math.log(profile["min_kwh"])
            high = math.log(profile["max_kwh"])
            center = math.log(profile["median_kwh"])
            for _ in range(counts.get(segment, 0)):
                sample = rng.gauss(center, profile["log_sigma"])
                bounded = math.exp(max(low, min(high, sample)))
                consumption = Decimal(str(bounded)).quantize(CENT, rounding=ROUND_HALF_UP)
                records.append({
                    "customer_id": f"SYN-{len(records) + 1:06d}",
                    "postal_code": postal_code,
                    "customer_segment": segment,
                    "billing_period": period,
                    "consumption_kwh": consumption,
                    "bill_amount": bill_for(consumption, profile),
                    "currency": currency,
                    "avoidable_rate_per_kwh": profile["avoidable_rate_per_kwh"],
                })

    table = pa.Table.from_pylist(records, schema=SCHEMA)
    # Claim a new directory before writing, even when two commands target the same path.
    output_path.mkdir()
    write_deltalake(output_path, table, mode="error")
    return table.num_rows


def main():
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=root / "config/pilot.json")
    parser.add_argument("--output", type=Path, default=root / "data/energy_billing")
    args = parser.parse_args()
    try:
        count = generate(args.config, args.output)
    except FileExistsError:
        parser.exit(1, f"Output already exists: {args.output}. Choose a new directory.\n")
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Generation failed: {exc}\n")
    print(f"Wrote {count:,} synthetic records to {args.output}")


if __name__ == "__main__":
    main()
