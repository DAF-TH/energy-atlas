# EnergyAtlas

EnergyAtlas is a static, map-centered application for exploring regional energy consumption, billing, and hypothetical savings using real geography and synthetic customer data. It is a practical project for the Codex Solutions Practitioner learning journey.

**Status:** Stage 05 Geographic Efficiency Intelligence is ready for engineering and Product Owner review. The pilot is localized to New Jersey, United States, using USD and the en-US locale.

Python writes local Delta Lake data. DuckDB validates and aggregates it for JSON export. Geographic boundaries are delivered as GeoJSON. HTML, CSS, vanilla JavaScript, and Leaflet will provide the map and analytics, served over lightweight HTTP without a persistent application backend.

Stage 03 verified the four Princeton District Census ZCTAs and migrated the analytical keys. See the [geographic design](docs/geographic-design.md) for acquisition, preparation, and live basemap limitations.

## Local setup

Use Git and Python 3.12. From the repository root, create an isolated environment and verify the development dependencies:

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
```

## Generate the synthetic billing table

```sh
if [ ! -e data/energy_billing ]; then
  python scripts/generate_synthetic_data.py
fi
python scripts/process_analytics.py
python -m pytest -q
```

The generator creates a new local Delta Lake table under `data/energy_billing/`. See the [synthetic data guide](docs/synthetic-data.md) for configuration, safe regeneration, schema, and dataset quality.

The processor validates the Delta snapshot and exports the aggregates to `web/generated/energy_analytics.json`. See the [analytical data contract](docs/analytical-data-contract.md) for the JSON format and the [functional calculation specification](docs/functional-calculations.md) for business formulas and acceptance checks.

## Run the atlas

The prototype needs the three generated assets under `web/generated/`. Keep existing valid assets. If any are missing, follow the checksum-gated [geographic preparation and analytics commands](docs/geographic-design.md#reproduce-acquisition-and-preparation).

```sh
python -m http.server 3000 --bind 127.0.0.1 --directory web
```

Open `http://127.0.0.1:3000/` when running on your own machine. Serve only `web/`, which keeps Delta and raw geography outside the document root. See the [visual design specification](docs/visual-design.md) for behavior, limitations, and validation. Run `node --test tests/*.test.mjs` after asset preparation.

Use the loopback bind for ordinary local viewing. A Cloud preview that requires inbound access may use `--bind 0.0.0.0` through its authorized port. The [decision support specification](docs/decision-support.md) describes the 0–30% slider and financial availability rules.

## Roadmap

| Stage | Scope |
| --- | --- |
| 00 | Repository foundation, architecture, and validation strategy |
| 01 | Reproducible synthetic Delta Lake billing data and validation |
| 02 | DuckDB processing, JSON export, and business calculation tests |
| 03 | Pilot territory selection and geographic data preparation |
| 04 | Map-first interface, filters, KPIs, and charts |
| 05 | Energy and financial savings simulation |
| 06 | Functional, analytical, geographic, accessibility, and performance checks |

The [approved project brief](docs/project-brief.md), the [A01 localization amendment](docs/project-brief-amendment-a01.md), and [engineering instructions](AGENTS.md) govern implementation. See the [architecture](docs/architecture.md), [MVP acceptance criteria](docs/acceptance-criteria.md), and [development log](docs/development-log.md) for design boundaries and stage outcomes.
