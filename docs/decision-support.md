# EnergyAtlas Decision Support Specification v1.0

| Approved decision | Implementation |
| --- | --- |
| DS-01 Continuous Efficiency Slider | Native 0–30% range with one-point increments, default zero, and immediate updates. Postal, segment, and metric changes preserve the reduction. Reset scenario clears only the reduction. Reset filters restores all defaults. Fit district changes only the viewport. |
| DS-02 Geographic Savings Intelligence | One Stage 04 Editorial Atlas with potential energy and financial savings metrics. The district comparison, tooltip, legend, and map use independent ZIP projections for the active segment. The selected ZIP determines the scenario panel scope. |
| DS-03 Intelligent Baseline Governance | Exact arithmetic and explicit financial diagnostics at the selected and ZIP scopes. Missing rates and inconsistent billing suppress complete financial projections while energy calculations remain available. |

## Interaction and presentation

The Efficiency scenario sits after the unchanged billing overview. It shows energy and financial savings, remaining energy and billing, effective billing reduction, and energy-rate coverage. Values are hypothetical monthly scenarios with fixed charges, rates, and customer behavior held constant. A selection with no observed customers displays an empty state. A slider change leaves the viewport and baseline comparison intact when a baseline metric is active.

## Calculations and exact units

[FCS v1.1](functional-calculations.md) governs the formulas and precedence. The engine accepts integer JavaScript Numbers for 0–100 whole percentage points. Fractions, strings, nonfinite numbers, and values outside the domain are rejected. The native control exposes 0–30%.

The browser retains the existing export fields in BigInt units of hundredths of kWh, cents, millionths of USD, and integer counts. Multiplication by whole percentage points represents values at scale four for kWh and scale eight for USD. Baseline operands are promoted to the same scale before subtraction. Ratios stay numerator/denominator pairs until display. Monetary and kWh output rounds half up to two decimals, MWh to three, and percentages to two. Independent display rounding can make the sum of shown area subtotals differ from the rounded district total. Geometry uses numeric conversions for classification indices and bar widths after exact integer calculations.

| State | Panel and map behavior |
| --- | --- |
| Zero reduction or energy | Zero financial savings and baseline remaining billing, including sources with missing rates. No rate-coverage ratio when energy is zero. |
| Positive reduction with positive unrated energy | Energy values remain available. Complete financial amounts and effective billing reduction are unavailable. A known zero rate counts as rated. Missing rates on zero-consumption rows do not affect availability. |
| Candidate exceeds billing | Reject the financial projection with an explicit diagnostic. Equality is valid. A district projection is also rejected when a selected ZIP would exceed its billing, even if another ZIP offsets it. The district scenario uses district operands and each map value uses its own ZIP operands. |
| No observed customers | Distinct map and comparison state. The panel gives a no-observations message. |
| Zero billed amount | Financial savings may be valid zero, but the effective billing reduction ratio is unavailable. |

## Stable savings scale

The moss palette runs from #DCE3D0 through #A3B693, #788C69, and #526B48 at the approved 40% polygon opacity. Let M be the maximum valid ZIP result at 30% for the chosen segment and savings metric. Four intervals span 0 through M. Exact quarter boundaries include the lower bound and exclude the upper bound except for the final maximum. The same scale applies as the slider moves or a ZIP is selected. The comparison bars use M as their fixed denominator. If M is zero there is a single valid-zero class. If no financial reference result is valid, disclose that fact without creating a maximum. A valid current value beyond the available domain, or a nonzero value without a reference, remains numeric with a † marker, a separate green-gray treatment, and no reference bar. A valid zero without a reference has its own pale treatment. Unavailable projections use a neutral dotted treatment and absent combinations retain the dashed empty treatment. Exact bounds remain accessible when the legend abbreviates them.

Higher absolute savings reflect the modeled reduction and available rates. They do not identify inefficient buildings or guarantee results.

## Regional reference

| Reduction | Energy saved kWh | Saved USD | Remaining kWh | Remaining USD | Billing reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0% | 0.00 | 0.00 | 911,978.09 | 200,424.63 | 0.00% |
| 10% | 91,197.81 | 18,242.44 | 820,780.28 | 182,182.19 | 9.10% |
| 30% | 273,593.43 | 54,727.31 | 638,384.66 | 145,697.32 | 27.31% |

The approved district data retain 1,000 customers, $182,424.352400 known avoidable cost, and 100% coverage. At 30%, the maximum ZIP values for all segments are 83,845.134 kWh (08534) and USD 15,606.573840 (08534). The 10% slider position keeps those reference maxima.

## Testing and limits

Run `node --test tests/*.test.mjs` and `python -m pytest -q` after preparing the approved local assets. Scenario tests cover the mathematical domain, exact reconciliation, half-up display and fractional cents, missing rates and zero values, billing safeguards, stable classification, exceptional reference cases, control persistence, and original metrics. Browser exception checks use a routed analytical response while preserving the actual generated assets. This stage introduces no rate forecasting, tariff inference, or additional basemap service. Whole percentage points are the supported engine and interface input representation.
