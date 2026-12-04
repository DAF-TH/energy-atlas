# EnergyAtlas Visual Design Specification v1.0

## Approved visual decisions

| Decision | Stage 04 implementation |
| --- | --- |
| VD-01 Editorial Atlas | Map at left and permanent field notes at right in an approximately 70/30 desktop split. The panel scrolls independently when needed. At 900 px and below, the map stacks above the notes. |
| VD-02 Territorial Watercolor | Four real Census ZCTAs with 40% fill opacity, thin sage outlines, and a stronger Forest Ink selection outline. An inset legend shows compact approximate ranges with a keyboard-accessible exact-bounds disclosure. |
| VD-03 Analytical Field Notes | Native Georgia headings, system sans-serif controls and body, tabular figures, precise KPIs, fine comparison bars, and a proportional customer diagram with exact text labels. |
| VD-04 Geographic First | Polygon selection, postal selector, and comparison rows share one state. Metric and segment changes render immediately while preserving pan and zoom. |

## Visual identity and layout

Use Archival Ivory `#F4F1E8`, Forest Ink `#344738`, Sage Graphite `#657365`, Pale Sage `#DCE3D0`, Soft Moss `#B5C5A2`, Mineral Ochre `#C5AD76`, Terracotta `#B87960`, Field Moss `#788C69`, and Archival Line `#CDD1C4`. Use darker `#535F53` for small supporting text and `#994426` for focus outlines. The warm paper surface is `#FAF8F0`. Use 31 px for the desktop masthead, about 20–25 px for key desktop numbers, 13–14 px for controls and body, and 12 px for captions. The mobile map uses short ZIP labels when space is limited. Cartographic labels use points verified inside polygon rings and outside holes. Try interior alternative points before suppressing collisions, with priority to the selected area and Central Princeton. The accessible selector and comparison rows always list all four areas.

## Assets, state, and controls

Load the [Stage 03 assets](geographic-design.md) as a group. Validate their provenance, bounding box, geometries and matching string ZIP keys, the versioned [analytical contract](analytical-data-contract.md), expected localization, synthetic status, and numeric fields before enabling interaction. Fit actual Leaflet GeoJSON bounds on startup. Missing or invalid assets produce an actionable alert and keep controls disabled.

Field notes present the selected postal scope, segment and period, three billing KPIs, a district-wide geographic comparison for the selected segment, and customer composition for the selected scope. The 100 dots approximate one percentage point of the selected customer count each. Exact counts and percentage labels accompany them. The empty state displays no dots. The footer discloses synthetic data and ZCTA interpretation and vintage.

Default state is district, all segments, energy. Polygon or comparison row activation toggles the selected ZIP. The postal and segment selectors offer equivalent keyboard access. Reset filters restores the default state while Fit district resets only the viewport. Metric selection changes the map, district comparison, and legend. Analytics are derived only from the local aggregate records. Scale-two values become BigInt cents or hundredths of kWh, and customer counts are exact integers. The overview displays MWh rounded half up to three decimals, with exact kWh available on hover and in the energy comparison. Billing is USD to two decimals. This implements FC-001–003. Stage 05 retains responsibility for scenario decisions and interface.

## Classification

Use four equal intervals over observed area totals for the selected segment and metric. Each interval includes its lower bound and excludes its upper bound, except the last interval includes the maximum. Calculate endpoints from exact quarter-scale integers. When compact ranges are used, show thousands to one decimal place and mark the ranges as approximate. The exact-bounds disclosure retains the original interval endpoints and inclusion rules. Postal selection changes the outline and selected chart row while the scale remains district-wide. The map and comparison use the same color assignments. Equal observations use one color and an explicit equal-values legend. An observed zero participates in the scale. An absent combination has a neutral fill, dashed outline, and “No observations” in the comparison. Invalid assets are handled by the load error state. Colors represent the selected metric and convey no inference about energy efficiency.

## Local runtime and fallback

The app serves static HTML, CSS, and ES modules with locally vendored Leaflet 1.9.4 from the npm distribution under BSD-2-Clause. The npm SHA-512 integrity was verified against registry metadata before extraction. No build or runtime CDN is needed for the app shell. OpenStreetMap Standard is configured separately from local data. Preserve the browser Referer, normal HTTP caching, and visible linked contributor attribution. A failed tile layer leaves the polygons, map controls, and analyses usable with a contextual map availability message. Follow the [basemap policy and connectivity notes](geographic-design.md#hybrid-basemap). The initial Stage 04 tile probe returned proxy CONNECT 403. After the authorized network change, Chromium verified the live district and neighborhood views. A separate test blocked tile requests to verify geometry-only fallback.

## Acceptance and traceability

| Scope | Evidence |
| --- | --- |
| FR-01–04, FC-001–003 | Exact totals from actual source rows by region, ZIP, segment, and combined filters. Tests include absent Industrial and half-up rounding. |
| FR-05–06 | Verified polygons, fit-to-territory, shared map/chart classification, correct max edge and equal-value behavior, four comparison rows retained across ZIP selections. Chromium verified live district and neighborhood context and a separately simulated tile failure. |
| FR-08–09 | Validate all three generated assets as a group, preserve string ZIPs, and display billing period, source vintage, attribution, and synthetic-data disclosure. |
| NFR-01–04 | Native static app, locally pinned map library, no external fonts, reproducible geographic pipeline, and 58,664 bytes of unchanged local runtime data. |
| NFR-07 | Semantic headings and labels, native keyboard controls, focus indicator, exact chart text, and no horizontal overflow at 390 px. Representative text pairs measured 5.94:1–9.39:1. Control boundaries measured 3.23:1 or higher against their tested surfaces. These are targeted checks. |

Initial local transfers are recorded as uncompressed file bytes. The HTML, CSS and two modules total 34,351 bytes. Leaflet JavaScript and CSS total 162,358 bytes. With the three data files, the initial local payload is 255,373 bytes, excluding optional vendor image requests and external tiles.

## Verification

Run `node --test tests/atlas-data.test.mjs` after preparing the local assets, and `python -m pytest -q` for the data pipeline. For manual review, serve `web/`, open the root route, and try 1440×900, 1280×720, and 390×844. Start with the regional totals, click 08534 twice to select and clear it, then select 08542 and Commercial and verify 50 customers. Switch to billed amount, then Industrial, and verify the legend changes and the dot diagram becomes an empty message. Use Tab, arrow keys, and Enter on the controls. Pan or zoom and verify that filter changes leave the view in place. Use Fit district to restore bounds. Block the tile host and confirm the map and analyses still work. Block one generated asset and confirm the alert appears and controls stay disabled.

Headless Chromium runs passed at all three sizes for the regional totals, polygon toggle, segment and ZIP controls, metric change, empty Industrial, keyboard reset, zoom preservation, Fit district, and layout. Separate blocked/missing and invalid asset runs confirmed the fallback and error states. No uncaught JavaScript exceptions were recorded in the successful runs. The R03 review confirmed live render and attribution at 1440×900, 1280×720 and 390×844, plus neighborhood zoom and a forced geometry-only fallback. No uncaught JavaScript errors were recorded. The forced fallback produced browser resource errors for the intentionally blocked tiles.

### Controlled refinements

- Compared 35%, 40%, and 45% over the same live Pennington neighborhood view. Selected 40% to preserve analytical color distinction and improve small street labels and residential footprint visibility under terracotta.
- Added unit-aware compact legend ranges, preserving an expandable exact list. On mobile the collapsed legend lays out ranges in two columns.
- Greater Princeton’s original center label collided with Central Princeton at laptop scale. Its new placement tries geometry-validated alternatives before hiding the label. All four permanent labels were visible in the reviewed laptop scene. Each area remains discoverable from the postal selector and comparison rows, and polygons provide pointer tooltips.
- Reduced panel content height from 791 to 714 px in the same 1280×720 commercial scenario, about 10%. Spacing was reduced around sections, totals and comparisons. Type sizes, customer dot proportions, exact counts, the map-first split, and the panel footer remain available.

Actual captures are in `/workspace/stage04-r03-review/` on the review machine. Open the PNG from its task link and use **Save as** to export it. On another checkout, use the local startup instructions above, set browser responsive mode to 1280×720, select Commercial and Billed amount, and use the browser developer tools’ **Capture screenshot** command. Repeat at 390×844 for the mobile view. Use the approved OSM host for live captures.

## Stage 05 decision support extension

The locked Stage 04 geometry, editorial split, type, and baseline metric palette carry forward. The Efficiency scenario section follows Billing overview with a native range, exact-value field notes, and a compact reset. Two new metrics use a dedicated moss palette and stable 30% district reference. The comparison retains all four ZIPs when one is selected. See [decision support](decision-support.md) for the interaction, scope, and availability rules. Stage 04 payload figures above are historical.
