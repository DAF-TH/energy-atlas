# Analytical data contract v1.0

Run `python scripts/process_analytics.py` from the repository root with the pinned environment active. The default input is `data/energy_billing/` and the generated asset is `web/generated/energy_analytics.json`. Use `--source`, `--config`, or `--output` to select alternate local inputs or a separate destination. Both default data locations are Git-ignored.

The `geographic_status` field comes from pilot configuration when provided and defaults to `provisional`. Use `census_zcta` only for the verified Census geography workflow in the [geographic design](geographic-design.md).

## Snapshot and validation

The processor reads a local Delta transaction snapshot using deltalake 1.7.0 with the DataFusion Arrow reader, normalizes text returned as Arrow string views with PyArrow 26.0.1, and registers that table in an in-memory DuckDB 2.0.1 connection. This path has been tested with deleted Delta rows and requires no DuckDB Delta extension or network service.

The Delta schema must expose the Stage 01 types for the eight required source columns. DuckDB SQL rejects an empty snapshot, missing or blank customer IDs, duplicate customer-period records, unsupported segments, unknown area IDs, wrong or missing period or currency, missing or negative consumption or bill amounts, and negative rates. Fixed-precision decimal types exclude non-finite values. Null rates are valid. Before writing, the aggregate counts must reconcile to the configured postal-area and segment populations. Any failed check leaves the existing export intact. A successful run replaces it atomically from a temporary file in the destination directory.

## JSON envelope

The top-level object contains `metadata` and `records`. The default metadata is:

```json
{
  "schema_version": "1.0",
  "dataset": "energy_billing",
  "country": "US",
  "state": "NJ",
  "currency": "USD",
  "locale": "en-US",
  "billing_period": "2026-11-01",
  "synthetic": true,
  "geographic_status": "census_zcta"
}
```

All metadata fields are strings except the boolean `synthetic`. The configuration supplies the localization and billing period, and validation requires matching source values for currency and period.

## Aggregate records

Each record covers one observed postal code and customer segment for the single period. Order is ascending by postal code, then customer segment. The pilot has eight records. A missing area/segment combination represents no observed customers and contributes zero to sums. The current export therefore has no Industrial row. Customer-level IDs stay in the local Delta table.

| Field | JSON type | Meaning and unit |
| --- | --- | --- |
| `postal_code` | string | Exact identifier, including leading zeros |
| `customer_segment` | string | `RESIDENTIAL`, `COMMERCIAL`, or `INDUSTRIAL` |
| `customer_count` | integer | Customers in the group |
| `consumption_kwh` | decimal string | Total energy, kWh, scale 2 |
| `bill_amount` | decimal string | Total billed, configured currency, scale 2 |
| `known_avoidable_cost` | decimal string | Sum of kWh times rate for rows with a known rate, configured currency, scale 6 |
| `rated_consumption_kwh` | decimal string | Energy with a known rate, kWh, scale 2 |
| `unrated_consumption_kwh` | decimal string | Energy with a missing rate, kWh, scale 2 |
| `missing_rate_customer_count` | integer | Customers with a null rate, including those with zero consumption |

DuckDB multiplies two-place energy by four-place rates in decimal and sums the products without row-level rounding. Decimal strings preserve every digit in JSON. Consumers should use exact decimal arithmetic or scaled integers before presentation rounding. Rated and unrated kWh partition total kWh. A zero rate contributes rated kWh and zero cost. A missing rate contributes unrated kWh and no known cost. An all-unrated group therefore reports zero known cost alongside its missing coverage. See the [functional calculation specification](functional-calculations.md) for how to interpret coverage and calculate hypothetical savings.
