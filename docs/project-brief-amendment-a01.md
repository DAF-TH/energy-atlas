# A01 — US Market Localization

The Product Owner approved the United States, New Jersey (NJ), as the pilot market, with USD billing and the `en-US` locale. This decision supersedes the pending currency decision in the [Master Project Brief v1.0](project-brief.md). The approved architecture, MVP scope, visual identity, and customer distribution continue to govern the project.

Retain the four provisional area identifiers until Stage 03. Store selected US ZIP codes as five-character strings to preserve leading zeros. The preferred geographic representation is US Census ZIP Code Tabulation Areas (ZCTAs), subject to Stage 03 feasibility and coverage checks. ZCTAs are Census statistical areas that approximate ZIP code service areas. Final ZIP codes and geometry remain open.

## Synthetic billing assumptions

| Segment | Minimum kWh | Target median kWh | Maximum kWh | Avoidable rate (USD/kWh) | Fixed monthly charge (USD) | Log-space dispersion |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Residential | 150 | 650 | 2,000 | 0.22 | 15.00 | 0.45 |
| Commercial | 500 | 1,800 | 6,000 | 0.16 | 35.00 | 0.55 |

The assumptions are illustrative and have no basis in actual New Jersey utility tariffs. Regenerate billing records from these assumptions. Seed 42, the 2026-11-01 billing date, the 850 residential and 150 commercial customers, the four-area distribution, the Delta schema, decimal rounding, and output protection carry forward from Stage 01.
