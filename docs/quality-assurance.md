# Quality assurance

Use the [full setup sequence](setup.md). Unit and integration suites run with `npm test` and `npm run test:integration`. The existing Python suite runs with `python -m pytest -q`. Run `npm run test:browser` after assembling the candidate. It serves an explicit copy of the packaged runtime under `/energy-atlas/`, forces tile failure, and exercises map controls, keyboard and pointer slider interactions, loading and error routes, financial safeguards, exact legend thresholds, responsiveness and attribution. It saves failure screenshots and traces in ignored `test-results/`. Set `EA_WEB_ROOT` to the extracted ZIP's `web/` directory to test that copy. Run the separate live smoke with `EA_LIVE=1 npm run test:browser -- --grep 'opt-in live'` only where the OSM tile host is authorized.

Targeted axe rules check accessible labels and names, language, title and contrast at desktop, laptop and mobile sizes. Playwright verifies native keyboard and pointer interactions, debounced status output, textual availability states, viewport preservation, and absence of horizontal overflow. This evidence does not certify WCAG conformance. The Product Owner accepted the lack of independent physical Windows and real screen-reader testing for the initial v1.0.0 synthetic-data demonstration. Those checks remain open, along with cross-browser review.

## Dependency inventory

| Tool | Verified version and license |
| --- | --- |
| Python | 3.12 series, PSF license |
| Node | 24.22.3, MIT and bundled third-party notices |
| Python packages | deltalake 1.7.0 and PyArrow 26.0.1, Apache-2.0; pytest 9.2.0, MIT; DuckDB 2.0.1, MIT; Shapely 2.1.2, BSD-3-Clause; PyProj 3.7.2, MIT |
| Browser testing | Playwright 1.65.2, Apache-2.0; axe-core and Playwright integration 4.14.1, MPL-2.0. The npm lock pins resolved development dependencies. |
| Leaflet | 1.9.4, BSD-2-Clause. Every vendored file matched its npm archive member. The archive SHA-512 was verified at Stage 04. |
| External data | U.S. Census Bureau 2020 ZCTA source snapshot and optional OpenStreetMap contextual tiles under provider policy |

Local `npm ci` and `pip check` passed. The npm registry audit reported zero known vulnerabilities in the installed Node test tree. `pip check` verifies dependency compatibility. A Python vulnerability audit was outside this check. CI runs Playwright-managed Chromium. Local qualification can use an existing compatible Chromium via `EA_CHROMIUM`.

## Release and licensing gates

The explicit package allowlist contains the app shell, vendored Leaflet and license, three approved runtime files, notices, release metadata, and checksums. The runtime excludes the original Census snapshot, customer Delta records, and development tooling. The engineering repo includes the identified U.S. Census Bureau federal source extract with attribution and provenance. The TIGERweb layer identifies the Bureau as the source, and U.S. federal government works are generally outside U.S. copyright under 17 USC §105. [Census layer](https://tigerweb.geo.census.gov/arcgis/rest/services/TIGERweb/PUMA_TAD_TAZ_UGA_ZCTA/MapServer/1?f=pjson) · [17 USC §105](https://www.law.cornell.edu/uscode/text/17/105)

The Product Owner selected All Rights Reserved for original material. The Product Owner confirmed attribution to Daniel Alberto Falcon dos Santos, to the extent applicable rights are held. Official packaging validates the finalized proprietary notice and the existing release authorization evidence. Third-party licenses remain intact. Windows and screen-reader checks are documented for [manual qualification](manual-qualification.md). [IP governance](intellectual-property.md)

## Stage 06-A/B local results

- Python: 41 passed. JavaScript: 11 independent unit and 4 pilot integration tests passed.
- Chromium: 10 core tests passed from the extracted ZIP under `/energy-atlas/`, including the three targeted axe viewport checks. The live test was skipped in the deterministic run and passed separately on approved OpenStreetMap access.
- Two clean source materializations reproduced the three approved data files byte for byte. A repeated package build with the same revision and toolchain produced the same ZIP bytes. Extracted file checksums passed.
- Runtime payload before compression and external tiles: 269,304 bytes. Application HTML, styles and modules contribute 48,282 bytes, Leaflet JS and CSS 162,358, geographic data and provenance 55,562, and analytics 3,102. The 1,952-byte increase from Stage 05 covers validation, scoped calculation, and accessibility changes.
- Actionlint 1.7.7 passed for both workflows. Hosted CI status is tracked on the protective draft PR. The deployment workflow was not run.

## Stage 06-C regression

Local qualification passed 67 Python tests, 11 independent Node unit tests, four approved-pilot integration tests, and ten Chromium checks against the extracted candidate under `/energy-atlas/`. The opt-in live tile smoke was skipped for this deterministic run. Tests exercised the official mode using disposable fixtures. The actual repository received no official release tag. The browser verified that the rights link serves the evaluation notice, and the three approved data hashes matched exactly.
