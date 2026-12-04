# Synthetic billing data

Stage 01 produces the local `data/energy_billing/` Delta Lake table at one record per customer per billing period. All customer identifiers, consumption values, and tariff assumptions are synthetic. Stage 03 mapped the four historical provisional keys to verified Census ZCTA identifiers. See the [A01 localization amendment](project-brief-amendment-a01.md) for the New Jersey pilot and Stage 03 ZIP and ZCTA requirements.

For deterministic postal migration, set `postal_generation_order` to the new ZIP strings in the old area order. If omitted, the generator sorts the keys as before. See the [geographic migration plan](geographic-design.md#deterministic-migration).

## Generate and validate

From the repository root with the [development environment](../README.md) active:

```sh
python scripts/generate_synthetic_data.py
python -m pytest -q
```

The command defaults to `config/pilot.json` and `data/energy_billing/`. Generation requires a new output directory whose parent already exists. To regenerate while keeping the current table, choose an unused path:

```sh
python scripts/generate_synthetic_data.py --config config/pilot.json --output data/energy_billing_rebuild
```

To restore the default output path, move the existing table to an unused backup path under `data/` before running the default command again. If a write fails after creating the directory, inspect that attempt's output and retry at a fresh path. Generated tables are ignored by Git.

## Configuration and rounding

The approved defaults use seed 42, a billing date of 2026-11-01, USD, and 850 residential and 150 commercial customers. The schema recognizes Industrial and generation requires its expected count to be zero. To change the distribution, update the four postal-area entries and their matching expected segment totals. Postal identifiers are JSON object keys and retain leading zeros. Store the monetary inputs and consumption bounds as decimal strings.

Consumption comes from a seeded lognormal draw, with log-space standard deviations of 0.45 for residential and 0.55 for commercial. These spread assumptions give commercial loads more relative variation. Draws outside a segment's bounds are clamped, so some values land exactly at the bounds. The configured medians center the underlying distributions. Sampling and clamping can affect the observed median. Sorted area identifiers and fixed segment order make repeated generation with the same configuration produce equal logical records on the tested Python toolchain.

Round consumption to 0.01 kWh using decimal round-half-up. Multiply the stored consumption by the configured avoidable rate, add the fixed monthly charge, and round the bill once to USD 0.01 using the same rule. The fixed charge remains in configuration. These amounts are illustrative and have no official tariff or statistical basis.

## Delta schema

| Field | Arrow type | Nullable |
| --- | --- | --- |
| customer_id | string | No |
| postal_code | string | No |
| customer_segment | string | No |
| billing_period | date32 | No |
| consumption_kwh | decimal128(12, 2) | No |
| bill_amount | decimal128(12, 2) | No |
| currency | string | No |
| avoidable_rate_per_kwh | decimal128(10, 4) | Yes |

The default profiles populate every avoidable rate. The nullable field preserves the approved source contract.

## Quality assessment

Delta read-back verified **1,000 records and 1,000 distinct customers**, totaling **911,978.09 kWh** and **USD 200,424.63**.

| Segment | Customers | Min kWh | Median kWh | Max kWh |
| --- | ---: | ---: | ---: | ---: |
| Residential | 850 | 157.19 | 646.06 | 2,000.00 |
| Commercial | 150 | 500.00 | 1,762.695 | 6,000.00 |
| Industrial | 0 | — | — | — |

| Postal area | Residential | Commercial | Total customers | Energy (kWh) | Billed (USD) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 08540 | 230 | 20 | 250 | 209,982.39 | 48,158.93 |
| 08542 | 200 | 50 | 250 | 241,351.73 | 52,038.60 |
| 08550 | 245 | 5 | 250 | 181,160.19 | 42,955.15 |
| 08534 | 175 | 75 | 250 | 279,483.78 | 57,271.95 |

The generated local table passed schema, population, bounds, and billing checks. The automated suite passed 15 tests using temporary directories, including deterministic read-back, invalid configuration, preservation of leading zeros, and protection of existing output.
