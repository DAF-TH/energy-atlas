# Development log

## Stage 00 — Project Foundation

Established the repository layout, architecture, acceptance checks, and local Python setup. The initial checkout contained the README, the approved brief, and the engineering instructions. The brief and engineering instructions were preserved.

### Decisions and lessons

- Target Python 3.12 for the local development environment. Git 2.56.1 and Python 3.12.14 were available in Cloud. Direct requirements are pinned to the versions exercised in onboarding. Transitive dependencies resolve through pip.
- Stage 01 uses `deltalake` for Delta Lake writes, `pyarrow` for explicit schemas and Decimal data, and `pytest` for tests. DuckDB is included for Stage 02 SQL validation and aggregation. Onboarding exercised the packages together, including the DataFusion-backed Delta-to-Arrow read followed by DuckDB aggregation. The final integration and export contract are Stage 02 decisions.
- Use empty Git placeholders for future components. Keep local datasets and generated browser exports in separate ignored locations so the eventual static server serves only public assets.
- Leaflet is approved by the brief. Its version and delivery method, any geographic tooling, and browser automation tooling remain open until their stages need them.

### Open prerequisites

- Stage 01 precedes territory selection. Review the proposed customer count and segment mix, then agree on configurable provisional string postal codes, seed, billing period, and currency before the first generation run. Final geographic and currency assumptions remain subject to pilot feasibility.
- Stage 02 must specify how aggregates preserve the weighted avoidable cost and missing-rate coverage. Verify that distinct counts remain correct across filters under the one-period, one-record-per-customer contract.
- Stage 03 must confirm polygon availability, licensing and attribution, and whether a proxy is needed. Confirm how map assets support local operation.

Stage 01 is technically ready to begin once Stage 00 is reviewed and the generation assumptions are agreed.

## Stage 01 — Synthetic Data Foundation

Gate 00 was approved. Created the configurable generator and the local `data/energy_billing/` Delta Lake table. The approved seed and provisional area distribution produced 1,000 unique customer-period records. The generated table passed direct read-back, schema, population, and billing checks. `python -m pytest -q` passed all 15 tests.

A clamped lognormal models differences in customer consumption with only Python's standard library. Decimal rounding uses the stored consumption as the billing input so the bill can be independently reconciled. Delta stores textual identifiers as strings. DataFusion can materialize them as Arrow string views, so schema validation checks the Delta contract directly and reproducibility compares logical row values.

Stage 02 can use this validated table after review. Pilot geography and the browser aggregate contract remain open. See the [synthetic data guide](synthetic-data.md) for the full quality assessment and regeneration instructions.

## Stage 01 Amendment A01 — US Market Localization

The Product Owner selected New Jersey, United States, with USD and the en-US locale. The [A01 amendment](project-brief-amendment-a01.md) supersedes the earlier pending currency decision and the original BRL pilot assumptions. The four area labels remain provisional. Stage 03 will evaluate US Census ZCTA feasibility and select ZIP codes as five-character strings.

Regenerated the Delta table from the updated synthetic parameters using seed 42. The prior BRL table was retained as a local ignored backup and no foreign exchange conversion was applied. Read-back verified 1,000 distinct customers, 911,978.09 kWh, and USD 200,424.63 billed. All 15 tests passed. See the [synthetic data guide](synthetic-data.md) for the current quality assessment.

## Stage 02 — Analytical Processing

Verified the approved main baseline at `83d01f9` and reused the existing A01 USD table. The pinned deltalake and PyArrow integration read the Delta snapshot, and in-memory DuckDB validated and aggregated the registered Arrow table. Tests confirmed that removed Delta records are excluded and invalid inputs leave an existing export intact.

The [analytical data contract](analytical-data-contract.md) defines eight default postal-and-segment aggregates with exact decimal strings and separate rated and unrated energy. The [functional calculation specification](functional-calculations.md) traces 13 calculations to the approved requirements and separates Stage 02 operand checks from later simulator verification.

The regional export reconciled 1,000 customers, 911,978.09 kWh, and USD 200,424.63. The exact known avoidable cost was USD 182,424.352400, with full energy-rate coverage. All 33 tests passed. The generated JSON is local and Git-ignored. Stage 03 still requires ZIP and ZCTA feasibility and selection after review.

## Stage 03 — Geographic Foundation, preliminary work

Verified the merged Stage 02 baseline and recorded the approved Princeton District hybrid map brief. The Cloud proxy denied access to the Census and basemap policy hosts. Candidate selection, authoritative geometry, basemap approval, and final ZIP migration remain blocked.

Added offline preparation and tests for geometry validity, connectivity, topology-preserving simplification, and safe output replacement. Fixture migration preserved all customer values apart from the intended test key change and reconciled the eight analytical groups. The pilot retains its provisional keys. See the [geographic design](geographic-design.md) for prerequisites, commands, and deferred checks.

### Stage 03-R01 acquisition recovery

The official documentation and TIGERweb requests succeeded on retry. Retained the original four candidates after verifying shared boundaries and New Jersey coverage. Generated four actual ZCTA features and migrated the active USD table while keeping a local backup. All 1,000 customer rows and eight aggregates were identical after applying the documented ZIP mapping. The measured local runtime data total was 58,664 bytes, and all 40 tests passed. OpenStreetMap Standard is the initial candidate based on current policy; its separate tile host was denied by the Cloud proxy. The preview uses verified local geometry. See the [geographic design](geographic-design.md) for the matrix, provenance, and remaining live tile checks.

## Stage 04 — Architectural Map Prototype

Built the static Princeton atlas with pinned local Leaflet, the approved watercolor classification, synchronized postal and segment controls, exact FC-001–003 totals, and field notes. The Stage 03 runtime data remained 58,664 bytes. See the [visual design specification](visual-design.md) for the approved decisions and verification.

The full Python suite passed 40 tests, and the native Node suite passed five tests. Headless Chromium passed desktop, laptop, mobile, and missing or invalid asset checks. The live OSM tile probe returned Cloud proxy CONNECT 403, so the geometry-only mode was verified. Awaiting human visual review. Stage 05 has not begun.

### Stage 04-R03 — Controlled visual refinements

Compared 35%, 40%, and 45% watercolor fills over live OpenStreetMap tiles and selected 40%. Compact legend labels preserve exact class bounds in a native disclosure. The mobile key now uses two columns. Greater Princeton’s label can use an alternate in-polygon anchor when its original anchor collides with Central Princeton. Reduced the laptop commercial panel’s content height from 791 to 714 px without reducing type sizes or changing any geographic or analytical data.

All 40 Python tests and six native Node tests passed. Chromium verified live desktop, laptop and mobile views, neighborhood zoom, ZIP and segment synchronization, keyboard access to exact ranges, and simulated tile failure. Local runtime data remains 58,664 bytes. The Stage 04 draft checkpoint is for engineering review and final artistic approval.

## Stage 05 — Geographic Efficiency Intelligence

Added the 0–30% scenario control, independent ZIP savings metrics, a fixed 30% moss reference scale, and complete-projection safeguards. The mathematical engine accepts whole percentage points through 100%. BigInt products and exact ratios preserve precision to display. The [decision support specification](decision-support.md) records DS-01–03. FCS v1.1 records FCS-R01–R06 and retains all 13 calculations and reference values.

The Python suite passed 40 tests and the Node suite passed 14 tests. Chromium passed live desktop, laptop, and mobile scenario checks, keyboard and filter interactions, and a simulated tile fallback. Isolated browser fixtures verified missing rates and inconsistent billing at ZIP and district scope without changing pilot data. The nine review screenshots are available from the Stage 05 task. The local initial payload is 267,352 bytes before compression and tiles, including 58,664 bytes of unchanged generated data. The protective draft checkpoint awaits independent engineering and Product Owner review.

## Stage 06-A/B — Quality and delivery

Branched from the merged Stage 05 baseline. Preserved the exact Census extract, added deterministic preparation and packaging, hardened scenario scope and operand checks, and added local, browser and hosted quality gates. The candidate excludes generated data from source control. No production deployment or official release was executed. See [Quality & Delivery](quality-delivery.md).

## Stage 06-C — Final integrity and proprietary governance

Refined the protected Stage 06 draft with separate official packaging, clean-source and revision guards, a same-run trusted publication manifest, and exact merged-main qualification requirements. Recorded the proprietary evaluation policy. The Product Owner subsequently confirmed attribution to Daniel Alberto Falcon dos Santos, to the extent applicable rights are held, and accepted the physical Windows and real screen-reader limitations for the initial v1.0.0 synthetic-data demonstration. QD-R07 corrects the archive checksum filename for official packaging. No real release tag, official archive, Pages deployment, or GitHub Release was published. [Quality & Delivery](quality-delivery.md) · [IP governance](intellectual-property.md)
