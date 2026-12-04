# EnergyAtlas Quality & Delivery Specification v1.0

| Decision | Stage 06-A/B evidence |
| --- | --- |
| QD-01 D — Professional Hybrid + Live Release | Reproducible static artifact and portable candidate with checksums. Manual Pages workflow prepared. Live deployment is 06-D. |
| QD-02 B — Automated Quality Gates | Separate unit, pilot, and browser checks with a candidate allowlist. CI applies the tests to PRs and main pushes. |
| QD-03 C — Product & Engineering Showcase | Actual desktop and mobile screenshots, product README, specifications, and a release manifest. |

**06-A** hardens financial inputs, accessibility, and geographic reproduction. **06-B** adds qualification, packaging, documentation, and delivery workflows. **06-C** requires independent review, human acceptance, and merge. **06-D** requires separate authorization for deployment, official package, tag, and GitHub Release. This draft covers 06-A/B.

## Finding register

| Finding | Disposition and implementation | Evidence and limits |
| --- | --- | --- |
| GEO-R05 | Preserve the exact public Census input and provenance under `sources/census/` | Declared source, copyright credit, size and digest verified. Raw input stays outside runtime outputs. |
| GEO-R06 | Gate processing by approved SHA-256 in `prepare_runtime.py` and geographic CLI | Mismatch regression keeps the output intact. Clean reproduction matches approved hashes. |
| GEO-R08 | Native PowerShell path in the [setup guide](setup.md) | Commands documented. Independent physical Windows qualification remains open and its absence is accepted for v1.0.0. |
| VIS-R07 | Split independent native Node unit tests and approved-pilot integration tests | Unit tests load no generated assets. Pilot tests verify actual geographic joins and totals. |
| VIS-R10 | Pinned Playwright suite under `tests/browser/` | Separate deterministic fallback and live smoke, with the packaged app served under `/energy-atlas/`. |
| VIS-R11 | Display validated publisher and vintage instead of a hardcoded year | Browser verifies approved source credit. |
| DS-R07 | Scenario API accepts records and explicit ZIP/segment scope | District postal operands are derived and reconciled internally. Tests cover local deficits, segment isolation, and valid individual ZIPs. |
| DS-R08 | Reject contradictory rate, energy, and customer operands | Unit fixtures and browser asset error case. Zero rates and zero consumption remain valid. |
| DS-R09 | Show incomplete positive-energy coverage at zero or positive reduction | Browser fixture rounds coverage to 100.00% while retaining the warning and financial precedence. |
| DS-R10 | Debounced polite scenario summary with a native slider | Chromium checks the settled announcement. Real screen-reader qualification remains open and its absence is accepted for v1.0.0. |
| DS-R11 | Optional billing graphic omitted | Approved scenario panel structure retained. |

Existing cross-asset validation, exact avoidable-rate inputs, loopback serving and accessible ZIP controls remain covered. See [qualification evidence](quality-assurance.md), [release manifest](release-manifest.md), and [deployment controls](deployment.md).

## Stage 06-C refinement register

| Finding | Implementation and evidence |
| --- | --- |
| QD-R01 | Explicit candidate and authorized official ZIP modes. Disposable-repo tests check deterministic official archives, the Pages tree, and notice delivery. |
| QD-R02 | Official mode checks the authorized HEAD, clean tracked checkout, Git blobs, qualified inputs, and approved runtime hashes. Candidate metadata discloses tracked changes and untracked runtime inputs. |
| QD-R03 | Trusted build manifest travels in a separate workflow artifact. Loopback tests exercise every file, corrupt manifests and content, malformed paths, missing files, and redirects. |
| QD-R04 | Manual main-only dispatch, owner-authorized annotated version tag, and live GitHub API evidence of successful CI for the exact main-push revision. Operational owner approval remains required. |
| QD-R05 | Verified immutable action updates for Node 24 and removed the optional Pages configuration action. Verify warnings in hosted qualification. |
| QD-R06 | Windows PowerShell, keyboard, and screen-reader instructions in [Manual qualification](manual-qualification.md). Physical Windows and real screen-reader execution remain unverified. The Product Owner accepted both limitations for the initial v1.0.0 synthetic-data demonstration. |
| QD-R07 | Candidate and official checksum files record the actual archive filename. | Disposable-repository tests resolve the manifest filename and independently recompute the archive digest in both modes. |

[IP Governance v1.0](intellectual-property.md) records the proprietary evaluation policy. The Product Owner confirmed the attribution to Daniel Alberto Falcon dos Santos, to the extent applicable rights are held. [Deployment sequence](deployment.md)
