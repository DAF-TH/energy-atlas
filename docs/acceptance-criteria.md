# MVP acceptance criteria

These checks apply when the corresponding features are implemented. The [approved project brief](project-brief.md) defines full requirements and formulas.

| Brief reference | Acceptance check |
| --- | --- |
| FR-01–04 | A region with at least four postal areas supports regional and individual views. All, Residential, and Commercial filters update total energy, billed amount, and distinct billed customers consistently. KPIs reconcile with the source. The data contract supports Industrial. |
| FR-05 | The map shows real geographic context, including streets and buildings where available. Users can switch between consumption, billed amount, and customer count. The legend identifies units and metrics. Postal polygons carry source metadata and identify official or proxy boundaries. |
| FR-06 | Postal-area energy and segment consumption charts remain consistent with the map, KPIs, and active filters. |
| FR-07 | For the active filters, multiplying energy by the chosen reduction yields estimated savings and remaining consumption. With valid rates, apply the reduction to consumption weighted by the corresponding avoidable rates and subtract estimated savings from billing. With missing required rates, identify financial estimates as unavailable or disclose an explicitly configured hypothetical rate. |
| FR-08 | The same seed and configuration reproduce the synthetic billing records. The pipeline validates the local Delta table, rejects invalid rows and duplicate customer-period records, preserves string postal codes, and exports validated aggregate JSON. |
| FR-09 | The interface discloses synthetic data status, billing period, currency, geographic sources, and scenario assumptions. Map metrics communicate measured values without classifying high consumption as confirmed inefficiency. |
| NFR-01–08 | The static app runs locally over HTTP. Only aggregate data reaches the browser. Filters and scenarios respond promptly. The map-first layout works on desktop and stacks on small screens. Controls have labels, contrast is readable, and values are available without relying on color alone. |

The [functional calculation specification](functional-calculations.md) traces the FR-01–04 and FR-07 calculations to acceptance checks and Stage 02 test evidence. The [analytical data contract](analytical-data-contract.md) covers FR-08 export validation and the FR-09 metadata.

The [geographic design](geographic-design.md#acceptance-and-requirements) tracks Stage 03 geographic acceptance and distinguishes fixture coverage from checks that require the verified territory.

## Validation strategy

- Use Pytest to cover schema, reproducibility, invalid-input and boundary cases, source-to-KPI reconciliation, and scenario calculations including missing avoidable rates.
- Check representative browser workflows for synchronized filters, metric and legend changes, reset, simulator behavior, and desktop and mobile layouts. Verify that served assets contain only aggregate and geographic data.
- Deliver local setup and execution instructions, including the public document root and data preparation steps.

The [Stage 04 visual acceptance checks](visual-design.md#acceptance-and-traceability) trace map and analytics behavior to FR-01–06, FR-08–09, and FC-001–003.

## Stage 05 decision support checks

FR-07 and FR-09 use [FCS v1.1](functional-calculations.md) and the [decision support specification](decision-support.md). Verify the interactive range, state persistence, fixed 30% map scale, regional and ZIP reconciliation, zero-reduction precedence, independent energy results, and explicit financial diagnostics. An empty segment retains the no-observations state.

Stage 06 qualifies the approved behavior through unit, pilot integration, browser, and package checks. See [qualification](quality-assurance.md) for evidence and remaining manual review.
