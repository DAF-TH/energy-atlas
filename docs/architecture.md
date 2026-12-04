# Architecture

EnergyAtlas is a static web application backed by an offline data preparation workflow. The [approved project brief](project-brief.md) governs requirements and data contracts.

The approved Princeton hybrid map combines local Census ZCTA and analytical assets with an optional external basemap. See the [geographic design](geographic-design.md) for the offline preparation contract and runtime fallback.

## Components and data flow

| Location | Responsibility |
| --- | --- |
| `config/` | Versioned, non-secret settings for synthetic generation and the pilot region once approved |
| `scripts/` | Reproducible Python generation, validation, DuckDB aggregation, and JSON export. Geographic preparation produces a separate lightweight GeoJSON asset. |
| `data/` | Local inputs and intermediate outputs, including the synthetic billing Delta Lake table |
| `web/` | Static HTML, CSS, vanilla JavaScript, Leaflet, and browser-safe assets. Generated exports belong under `web/generated/`. |
| `tests/` | Pytest coverage for data contracts and calculations, with targeted browser validation once the interface exists |

1. Generate seeded synthetic billing records and write the local Delta Lake table.
2. Validate the schema and billing rules, then use DuckDB to aggregate by postal code and segment for JSON export.
3. Prepare geographic polygons as GeoJSON with string postal codes and source and boundary metadata.
4. Serve `web/` over lightweight HTTP. The browser joins the aggregates to the geography and applies filters, charts, map styling, and scenario calculations locally.

## Boundaries

- Keep customer-level records in the local pipeline. Only aggregates and geographic assets reach the browser. Serve `web/` as the document root.
- Preserve leading zeros in postal codes across the Delta, JSON, and GeoJSON boundaries. Use decimal amounts in the Python and SQL pipeline.
- Keep the MVP to one billing period and one currency. Validate the uniqueness of customer-period records before treating grouped distinct counts as additive across the pilot dataset.
- Preserve enough aggregate information to calculate financial savings from avoidable energy rates and detect missing rate coverage. Define and test that export contract in Stage 02. Document any hypothetical rate explicitly.
- Use a lightweight two-dimensional Leaflet map and distinguish official postal boundaries from proxies. Confirm map asset delivery, attribution, and local execution requirements during geographic feasibility review.
- Use local processing and static HTTP. The MVP requires no persistent backend, database service, heavy frontend framework, or cloud infrastructure.

The [Stage 04 visual specification](visual-design.md) documents the static Leaflet shell, local asset validation, exact KPI aggregation, interaction state, and optional tile layer.

## Stage 05 extension

The same browser state now includes one reduction percentage. The pure scenario engine derives exact products from the already validated export and feeds the notes panel and both scenario map metrics. The Stage 04 baseline map and chart stay independent of slider movement. See the [decision support specification](decision-support.md).

Stage 06 binds scenario calculations to selected records and reconciled postal totals. The checksum-gated offline pipeline, runtime allowlist and Pages controls are documented in [Quality & Delivery](quality-delivery.md).
