# EnergyAtlas

EnergyAtlas is a static, map-centered application for exploring regional energy consumption, billing, and hypothetical savings using real geography and synthetic customer data. It is a practical project for the Codex Solutions Practitioner learning journey.

**Status:** Stage 01 synthetic data foundation and Amendment A01 are complete. The pilot is localized to New Jersey, United States, using USD and the en-US locale.

Python writes local Delta Lake data. DuckDB validates and aggregates it for JSON export. Geographic boundaries are delivered as GeoJSON. HTML, CSS, vanilla JavaScript, and Leaflet will provide the map and analytics, served over lightweight HTTP without a persistent application backend.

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
python scripts/generate_synthetic_data.py
python -m pytest -q
```

The generator creates a new local Delta Lake table under `data/energy_billing/`. See the [synthetic data guide](docs/synthetic-data.md) for configuration, safe regeneration, schema, and dataset quality.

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
