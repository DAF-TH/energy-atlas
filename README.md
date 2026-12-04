# EnergyAtlas — Geographic Efficiency Intelligence

**Real geography. Synthetic data. Transparent calculations.**

EnergyAtlas maps monthly energy use and billing across four Princeton, New Jersey postal areas. Explore Greater Princeton (08540), Central Princeton (08542), Princeton Junction (08550), and Pennington (08534) using 1,000 synthetic customer records aggregated into browser-ready data. The underlying Census ZCTAs approximate postal delivery areas.

![EnergyAtlas desktop baseline with Princeton district map and billing field notes](docs/images/desktop-baseline.jpg)

- Filter by ZIP and customer segment, then switch among consumption, billing, billed customers, energy savings, and financial savings.
- Explore a hypothetical 0–30% efficiency scenario with exact financial arithmetic and visible rate-coverage limits.
- Keep the map and analytics usable when external OpenStreetMap tiles are unavailable.

[Desktop financial scenario at 30%](docs/images/desktop-financial-30.jpg) · [Mobile scenario](docs/images/mobile-scenario.jpg) · [User guide](docs/user-guide.md)

## Quick start

Use Python 3.12 and Node 24.22.3 for development. From an activated virtual environment:

```sh
python -m pip install -r requirements.txt
python scripts/prepare_runtime.py
python -m http.server 3000 --bind 127.0.0.1 --directory web
```

Open `http://127.0.0.1:3000/`. The portable candidate ZIP has prepared data and needs only a static HTTP server. See [setup and PowerShell instructions](docs/setup.md).

## Engineering and release status

A checksum-pinned Census extract supplies Leaflet geometry. Python prepares and validates the local synthetic Delta table, DuckDB produces approved aggregates, and browser modules model scenarios from those aggregates. The static release contains only allowlisted runtime files.

Stage 06-A/B qualifies a **v1.0.0 Princeton Edition release candidate**. It includes automated quality gates and a manual GitHub Pages workflow. Public deployment and the official release await separate approval. Original software follows the proprietary evaluation policy. The Product Owner confirmed attribution to Daniel Alberto Falcon dos Santos, to the extent applicable rights are held. [IP governance](docs/intellectual-property.md) [Quality and delivery](docs/quality-delivery.md) · [Release manifest](docs/release-manifest.md) · [Deployment](docs/deployment.md) · [Third-party notices](THIRD_PARTY_NOTICES.md)

[Product brief](docs/project-brief.md) · [Architecture](docs/architecture.md) · [Analytical contract](docs/analytical-data-contract.md) · [FCS v1.1](docs/functional-calculations.md) · [Geography](docs/geographic-design.md) · [Visual design](docs/visual-design.md) · [Decision support](docs/decision-support.md)
