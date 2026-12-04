# EnergyAtlas Functional Calculation Specification v1.0

This specification defines what EnergyAtlas calculates and why. The [Master Project Brief v1.0](project-brief.md) and [A01 amendment](project-brief-amendment-a01.md) govern the scope. See the [analytical data contract](analytical-data-contract.md) for the representation of the inputs.

## Rules for every calculation

Apply the same regional, postal code, customer segment, or combined postal-and-segment selection to every input. Sum the selected groups before dividing, applying a scenario, or rounding. An absent combination contributes zero to additive measures. An unknown postal code is a filter validation error. The validated source covers one billing period and one currency, with one record per billed customer. Counts from disjoint groups are therefore additive within that period. Comparisons across multiple periods would require distinct-customer logic.

Retain exact decimal inputs and intermediate products. Round half up only for display, using en-US formatting. Display USD amounts to cents, energy to two decimals in kWh or three decimals in MWh, USD/kWh rates to four decimals, and percentages to two decimals. Divide kWh by 1,000 for MWh presentation. Counts are whole numbers. Retain enough precision in division to round only the final display value. A missing rate is distinct from a known zero rate, and a zero denominator yields “Unavailable” for ratios. Validated consumption, bill amounts, dates, and customer identifiers are required inputs.

Scenarios apply one hypothetical reduction fraction `r` from 0 to 1 inclusive to the selected consumption. Fixed charges remain unchanged. Rates, tariffs, and customer behavior are held constant. Savings are hypothetical, and high consumption alone cannot establish inefficiency. The variance between recorded bill rounding and the exact avoidable component remains in the baseline bill. The simulator uses the known rate basis without substituting effective billed cost.

## Scenario precedence

Apply these rules in order after validating that the reduction fraction is between 0% and 100%.

1. **Zero consumption.** Energy and financial savings are zero, remaining consumption is zero, and remaining billing equals the baseline bill even if a zero-consumption customer has a missing rate. Energy-denominated ratios are unavailable.
2. **Positive unrated consumption.** Complete financial savings, remaining billing, and effective billing reduction are unavailable, including at a 0% reduction. Energy savings and remaining consumption are still calculated independently.
3. **Full coverage with positive consumption.** Apply the selected reduction. At 0%, savings are zero and remaining energy and billing equal their baseline values.

Effective billing reduction is unavailable whenever baseline billing is zero. Stage 02 tests validate the export operands and reference arithmetic. Exercising this precedence in the browser is a Stage 05 acceptance check.

## Inputs and outputs

- **E** is selected total consumption in kWh. **B** is selected total billed amount in USD. **N** is selected distinct billed customers.
- **A** is the sum of selected kWh × USD/kWh across records with known rates, in USD. **R** is rated consumption and **U** is unrated consumption, both in kWh. Rated energy includes records with a known zero rate.
- **r** is a dimensionless reduction fraction. **S** is estimated financial savings in USD from FC-010. **100 × ratio** expresses a percentage.
- Worked examples below use two customers with 60 and 40 kWh, USD 18.00 and USD 12.00 bills, and respective rates of USD 0.20/kWh and USD 0.325/kWh. Thus E = 100 kWh, B = USD 30.00, N = 2, A = USD 25.00, R = 100 kWh, and U = 0. Scenario examples use r = 0.10.

## Calculation catalog

The filtering, precision, and assumptions above apply to each calculation. Each acceptance check also applies to a combined postal-and-segment selection.

| ID and name | Business purpose and scope | Formula and output | Missing or zero handling and acceptance criteria | Worked example |
| --- | --- | --- | --- | --- |
| FC-001 Total Energy Consumption | Measure monthly usage. MVP KPI. | Sum selected kWh → kWh, with optional MWh display. | Empty selection sums to zero. Area and segment sums reconcile to the region. | 60 + 40 = 100.00 kWh |
| FC-002 Total Billed Amount | Measure total monthly billed cost, including fixed charges. MVP KPI. | Sum selected bill amounts → USD. | Empty selection sums to USD 0.00. Reconcile to recorded billing. | USD 18.00 + USD 12.00 = USD 30.00 |
| FC-003 Distinct Billed Customers | Measure the billed population. MVP KPI. | Count distinct selected customer IDs → customers. | Empty selection returns zero. A customer occurs once in the validated period, so aggregate counts equal the distinct source count. | Two unique customers → 2 |
| FC-004 Average Consumption per Customer | Compare usage on a per-customer basis. Supporting indicator. | E ÷ N → kWh/customer. | Unavailable if N = 0. Divide selected totals before display rounding. | 100 ÷ 2 = 50.00 kWh/customer |
| FC-005 Average Billing per Customer | Compare billed cost on a per-customer basis. Supporting indicator. | B ÷ N → USD/customer. | Unavailable if N = 0. Divide selected totals and include fixed charges in B. | USD 30.00 ÷ 2 = USD 15.00/customer |
| FC-006 Effective Billed Cost | Explain the all-in cost per unit of recorded consumption. Supporting indicator. | B ÷ E → USD/kWh. | Unavailable if E = 0. Includes fixed charges and cannot serve as an avoidable tariff. | USD 30.00 ÷ 100 = USD 0.3000/kWh |
| FC-007 Energy-Weighted Avoidable Cost | Describe the unit cost of rated energy. Supporting indicator. | A ÷ R → USD/kWh of rated energy. | Unavailable if R = 0. Weight rates by energy and disclose incomplete coverage where U > 0. Known zero rates contribute energy to R. | USD 25.00 ÷ 100 = USD 0.2500/kWh |
| FC-008 Avoidable Rate Coverage | Show how much energy has known rates. Supporting indicator. | 100 × R ÷ E → percent of consumption. | Unavailable if E = 0. Equal to 100% only if all positive energy is rated. Missing-rate customer count is a separate diagnostic. | 100 × 100 ÷ 100 = 100.00% |
| FC-009 Estimated Energy Savings | Quantify hypothetical energy avoided. Stage 05 MVP simulator. | E × r → kWh, optionally MWh. | Zero if E = 0 or r = 0. Reject r outside [0, 1]. Rates do not affect energy savings. | 100 × 0.10 = 10.00 kWh |
| FC-010 Estimated Financial Savings | Quantify hypothetical avoidable billing. Stage 05 MVP simulator. | A × r → USD, when U = 0. | Unavailable if U > 0. With zero consumption, savings are USD 0.00 even if a rate is missing. Preserve fractional cents through the calculation. | USD 25.00 × 0.10 = USD 2.50 |
| FC-011 Estimated Remaining Consumption | Show energy after the hypothetical reduction. Stage 05 MVP simulator. | E − FC-009 → kWh, optionally MWh. | Zero for E = 0 and unchanged at r = 0. Savings plus remaining energy equal E before rounding. | 100 − 10 = 90.00 kWh |
| FC-012 Estimated Remaining Billing | Show the baseline bill less avoidable savings. Stage 05 MVP simulator. | B − S → USD. | Unavailable if S is unavailable. Equals B with zero energy. Subtract only modeled avoidable savings and retain fixed charges. | USD 30.00 − USD 2.50 = USD 27.50 |
| FC-013 Effective Billing Reduction | Explain the proportion of baseline billing avoided. Supporting Stage 05 calculation. | 100 × S ÷ B → percent of baseline billing. | Unavailable if B = 0 or S is unavailable. Use the original bill as denominator. | 100 × USD 2.50 ÷ USD 30.00 = 8.33% |

## Reference values from Stage 02

All rows below use the default regional selection. Displayed values are rounded according to the rules above. The exact known avoidable cost before scenario scaling is USD 182,424.352400.

| Calculation | Regional result |
| --- | ---: |
| FC-001 Total Energy Consumption | 911,978.09 kWh |
| FC-002 Total Billed Amount | USD 200,424.63 |
| FC-003 Distinct Billed Customers | 1,000 |
| FC-004 Average Consumption per Customer | 911.98 kWh/customer |
| FC-005 Average Billing per Customer | USD 200.42/customer |
| FC-006 Effective Billed Cost | USD 0.2198/kWh |
| FC-007 Energy-Weighted Avoidable Cost | USD 0.2000/kWh |
| FC-008 Avoidable Rate Coverage | 100.00% |
| FC-009 Estimated Energy Savings at 10% | 91,197.81 kWh |
| FC-010 Estimated Financial Savings at 10% | USD 18,242.44 |
| FC-011 Estimated Remaining Consumption at 10% | 820,780.28 kWh |
| FC-012 Estimated Remaining Billing at 10% | USD 182,182.19 |
| FC-013 Effective Billing Reduction at 10% | 9.10% |

| Scenario | Energy savings (kWh) | Financial savings (USD) | Remaining energy (kWh) | Remaining billing (USD) | Billing reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0% | 0.00 | 0.00 | 911,978.09 | 200,424.63 | 0.00% |
| 10% | 91,197.81 | 18,242.44 | 820,780.28 | 182,182.19 | 9.10% |
| 30% | 273,593.43 | 54,727.31 | 638,384.66 | 145,697.32 | 27.31% |

## Requirements and verification

| Calculations | Brief traceability | Stage 02 automated evidence and remaining verification |
| --- | --- | --- |
| FC-001–003 | FR-01–06, FR-08, §9 totals | `test_pilot_export_reconciles_at_each_filter_grain` checks region, postal, segment, and combined totals and distinct source reconciliation. `test_invalid_rows_preserve_existing_export` checks duplicate customer-period rejection. Browser filter presentation is a later check. |
| FC-004–006 | Supporting derivations of FR-04 inputs and FR-08 | `test_pilot_export_reconciles_at_each_filter_grain` verifies every operand across filter scopes. Ratio values above are reference calculations. Presentation and empty-denominator behavior require tests if these indicators are implemented. |
| FC-007–008 | FR-07–09, §9 avoidable rates and disclosure | `test_mixed_rate_coverage_and_exact_cost` verifies the rated and unrated operands, fractional-cent costs, known zero rates, zero consumption, and null-rate customers. Ratio rendering remains deferred. |
| FC-009–012 | FR-07, FR-09, §9 savings and remaining values | `test_scenario_inputs_keep_fractional_cents` checks independent reference arithmetic using the export. `test_mixed_rate_coverage_and_exact_cost` verifies the data needed to detect incomplete financial coverage. Simulator logic, invalid reductions, and filter interactions remain Stage 05 checks. |
| FC-013 | Supporting derivation of FR-07, subject to FR-09 transparency | `test_scenario_inputs_keep_fractional_cents` verifies the financial savings and baseline bill operands. Direct ratio, zero billing, and display checks are deferred if this supporting calculation is used. |

Stage 02 verifies the data and operands for all 13 calculations. FC-004–008 and FC-013 are supporting indicators, with no added MVP display requirement.
