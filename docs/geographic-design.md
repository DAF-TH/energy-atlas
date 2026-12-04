# Geographic Design Brief v1.0

The approved pilot is Princeton District, New Jersey, United States. EnergyAtlas will use a two-dimensional Leaflet map with four neighboring Census ZCTAs, five-character ZIP keys, local geometry and analytical JSON, and an external contextual basemap. The Architectural Energy Map uses an editorial, minimalist palette of ivory, moss green, ochre, and terracotta. The future layout allocates approximately 70% to the map and 30% to the analytical panel. Energy records are synthetic, with USD and en-US presentation.

## Territory and provenance

The U.S. Census Bureau TIGERweb layer reports January 1, 2020 vintage, a string `ZCTA5` field, Query capability, and GeoJSON support. Its native map service CRS is EPSG:3857. The filtered extract requests WGS84 longitude-latitude (EPSG:4326). All six candidate polygons were returned, were valid, and were covered by New Jersey in the TIGERweb States layer (STATE 34). Census ZCTAs are statistical areas that approximate ZIP delivery areas. Attribute the geometry to the U.S. Census Bureau and identify the product and vintage. The Census geographic data are available for public use. Keep Census branding out of any implication of endorsement. [ZCTA guidance](https://www.census.gov/programs-surveys/geography/guidance/geo-areas/zctas.html) · [TIGERweb layer metadata](https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/PUMA_TAD_TAZ_UGA_ZCTA/MapServer/1?f=pjson) · [New Jersey boundary query](https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/State_County/MapServer/0/query?where=STATE%3D%2734%27&outFields=STATE%2CNAME&outSR=4326&f=geojson)

The original group is retained. Greater Princeton anchors the district and shares a positive-length boundary with all three other selections. The group includes central Princeton and the surrounding Princeton Junction and Pennington context, permitting comparison of the compact core and broader surrounding areas. Among the six candidates, 08536 touches 08540 and 08550, and 08544 touches 08540 and 08542. Some alternate combinations score higher on compactness alone, but the original connected group preserves all four proposed community contexts. ZCTA polygons establish territorial coverage. The residential/commercial energy allocation is synthetic, and actual street, building, and land-use detail must be checked in live basemap integration.

| Original key | Selected ZIP | Label | Customers | Energy kWh | Billed USD |
| --- | --- | --- | ---: | ---: | ---: |
| PROVISIONAL-01 | 08540 | Greater Princeton | 250 | 209,982.39 | 48,158.93 |
| PROVISIONAL-02 | 08542 | Central Princeton | 250 | 241,351.73 | 52,038.60 |
| PROVISIONAL-03 | 08550 | Princeton Junction | 250 | 181,160.19 | 42,955.15 |
| PROVISIONAL-04 | 08534 | Pennington | 250 | 279,483.78 | 57,271.95 |

Adjacency matrix in meters of shared original boundary, measured after projection to EPSG:32111. Zero indicates no shared segment.

| ZIP | 08534 | 08540 | 08542 | 08550 |
| --- | ---: | ---: | ---: | ---: |
| 08534 | — | 7,678 | 0 | 0 |
| 08540 | 7,678 | — | 7,177 | 6,800 |
| 08542 | 0 | 7,177 | — | 0 |
| 08550 | 0 | 6,800 | 0 | — |

## Reproduce acquisition and preparation

Ordinary setup uses the preserved snapshot under `sources/census/` and the [unified preparation command](setup.md). The historical acquisition procedure below records the exact upstream query.

Retrieved December 4, 2026 UTC (December 3 in the project user's time zone). The six-feature response was 230,645 bytes with SHA-256 `2d84fc9e4e21055714a76700e9b260b455d22fcb8f7e6929c4f8a4a66c161a51`. The query returns only ZIP keys and geometry. It avoids the nationwide download and leaves simplification to the local shared-boundary workflow.

From the repository root, use the Python 3.12 virtual environment and dependencies in the [README](../README.md). In Bash, run:

```bash
set -e
mkdir -p data/stage03
layer=https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/PUMA_TAD_TAZ_UGA_ZCTA/MapServer/1
curl -fsSG --max-time 60 --max-filesize 5000000 -o data/stage03/candidates.download.geojson \
  -w '%{url_effective}\n' "$layer/query" \
  --data-urlencode "where=ZCTA5 IN ('08540','08542','08550','08534','08536','08544')" \
  --data-urlencode 'outFields=ZCTA5' --data-urlencode 'returnGeometry=true' \
  --data-urlencode 'outSR=4326' --data-urlencode 'f=geojson' > data/stage03/source-url.txt
printf '%s  %s\n' \
  2d84fc9e4e21055714a76700e9b260b455d22fcb8f7e6929c4f8a4a66c161a51 \
  data/stage03/candidates.download.geojson | sha256sum --check
mv data/stage03/candidates.download.geojson data/stage03/candidates.geojson

python scripts/prepare_geography.py \
  --source data/stage03/candidates.geojson \
  --sha256 2d84fc9e4e21055714a76700e9b260b455d22fcb8f7e6929c4f8a4a66c161a51 \
  --labels config/princeton-zcta-labels.json --zip-field ZCTA5 \
  --source-url "$(cat data/stage03/source-url.txt)" --vintage 2020-01-01 \
  > data/stage03/metrics.json

python - <<'PYTHON'
import json
from pathlib import Path

work = Path("data/stage03")
metadata = json.loads((work / "metrics.json").read_text())
metadata.update(
    publisher="U.S. Census Bureau",
    dataset="TIGERweb 2020 Census ZIP Code Tabulation Areas",
    vintage="2020-01-01",
    retrieval_date_utc="2026-12-04",
    output_crs="EPSG:4326",
    source=(work / "source-url.txt").read_text().strip(),
)
Path("web/generated/pilot_geography_metadata.json").write_text(
    json.dumps(metadata, indent=2) + "\n", encoding="utf-8"
)
PYTHON

if [ ! -e data/energy_billing ]; then
  python scripts/generate_synthetic_data.py
fi
python scripts/process_analytics.py
```

The retrieval date in metadata records when the approved source was acquired. The upstream layer is live, so this procedure verifies the response bytes before reusing that provenance. If the checksum differs, stop before preparation and keep the new response as a separate candidate. Compare the layer metadata and candidate ZIPs against the approved extract. Check for serialization-only differences, then compare geometry, shared edges, adjacency, extent and asset size. If the approved extract is unavailable, obtain it from a preserved local copy or have the candidate reviewed as a new baseline. Record the new checksum, retrieval date, and verification results after approval. Until then, keep the existing geometry and exports.

Shapely validates polygon coverage, shared edges, and connectivity. PyProj projects into NAD83 / New Jersey (EPSG:32111, meters) for 15 m coverage simplification, then converts back to WGS84. The output preserves adjacency with no overlaps and a maximum symmetric area difference of 0.3231% (08542). The processor checks a 1% limit before replacing an existing asset.

The four-feature GeoJSON has bounds `[-74.858356, 40.241759, -74.566617, 40.460841]` (west, south, east, north). The simplified group covers 245.60 km² with compactness 0.1549 (4π × area ÷ perimeter²). Vertex count fell from 4,605 to 1,344. Each Polygon or MultiPolygon feature carries string `postal_code`, `label`, `boundary_type` of `census_zcta`, `source`, and `vintage`.

| Local runtime data | Bytes | Budget |
| --- | ---: | ---: |
| `pilot_geography.geojson` | 54,348 | 150,000 |
| `pilot_geography_metadata.json` | 1,214 | 10,000 |
| `energy_analytics.json` | 3,102 | About 3,100 |
| **Combined** | **58,664** | **165,000** |

The generated PNG preview shows the measured Census geometry and is a review artifact outside the runtime data budget. External basemap traffic is additional. Raw downloads and generated outputs remain Git-ignored.

## Migration and regression

The active config sets `postal_generation_order` to 08540, 08542, 08550, 08534 to preserve the old area sequence despite the new sort order. `geographic_status` is `census_zcta`. The existing USD table was retained under `data/energy_billing_pre_stage03`. Before switching the active table, a side-by-side comparison confirmed all 1,000 customer IDs and non-geographic fields were identical and all eight aggregates changed only in postal key. The active analytical and GeoJSON postal sets are identical.

Regional totals remain 1,000 customers (850 residential, 150 commercial, zero Industrial), 911,978.09 kWh, USD 200,424.63 billed, and USD 182,424.352400 known avoidable cost. Rated energy remains 100%. The original JSON envelope and FCS calculation definitions carry forward.

## Hybrid basemap

**Initial candidate: OpenStreetMap Standard.** Its published raster endpoint is `https://tile.openstreetmap.org/{z}/{x}/{y}.png`. Normal interactive viewing needs no API key. Show visible © OpenStreetMap contributors attribution linked to the copyright page. Browser requests must retain a valid Referer, and clients must identify themselves and respect HTTP caching headers. If the cache cannot interpret those headers, retain tiles for at least seven days. Bulk download, prefetch, and offline packs are prohibited. Service is best effort and access can be withdrawn. The browser needs HTTPS access to `tile.openstreetmap.org`. The Cloud proxy returned CONNECT 403 for that separate runtime host, so actual Princeton labels, street and building detail, and usable zoom limits remain unverified. Evaluate overview and neighborhood views interactively during integration. [OSMF tile policy](https://operations.osmfoundation.org/policies/tiles/) · [OpenStreetMap copyright](https://www.openstreetmap.org/copyright)

**Alternative: CARTO Positron.** CARTO documents raster delivery and requires a CARTO-issued API key for the free services. Its key page identifies eligibility, request limits, and URL instructions. Preserve visible © OpenStreetMap contributors and © CARTO attribution. CARTO prohibits server-side proxying or caching and browser/device caching longer than 30 days. Keep Positron as a muted architectural alternative if the Product Owner accepts the terms and obtains a key. No account, key, or subscription was created. Check the issued endpoint and supported zooms before enabling it. [CARTO terms](https://carto.com/legal/basemap-terms/) · [CARTO key guidance](https://carto.com/basemaps/apikey/)

The Census guidance and layer metadata, OSMF policy, CARTO terms, and CARTO key guidance all returned HTTP 200 on retry. Keep endpoint, attribution, authentication, and zoom limits separate from local assets. If contextual tiles fail, retain the local ZCTA geometry and analytical data and show a tile availability notice. Keep the Census source attribution visible independently of the basemap.

## Acceptance and traceability

| Requirement | Evidence |
| --- | --- |
| FR-01 | Four valid New Jersey Census ZCTAs with a connected shared-boundary graph |
| FR-05 | Simplified local polygon coverage verified and previewed. Live street, building, and zoom evaluation remains part of tile integration. |
| FR-08 | Exact join keys, preserved customer fields, and reconciled regional, segment, and postal aggregates |
| FR-09 | Census attribution and vintage, statistical boundary meaning, and synthetic USD data identified |
| NFR-01, NFR-03, NFR-06, NFR-08 | Local data below budgets, reproducible source and preparation, optional remote tile dependency, and a geometry-only fallback design |

Defer FC-007 terminology clarification, the 0% reduction treatment with missing rates, prevention of negative estimated billing, and exact browser-side decimal calculation behavior to Stage 05 review. The current FCS definitions are preserved.
