# EnergyAtlas — Internal District Intelligence
**Proposed architecture v0.1 | Internal proof of value | Not implemented in v1.0.0**

![Monthly district intelligence architecture](images/internal-district-architecture.svg)

## Executive overview
Reuse existing enterprise data and hosting to deliver a few private district microsites for Energy Efficiency employees. One monthly batch prepares approved ZIP/segment summaries and AI-assisted intelligence. The browser reads the district's versioned JSON snapshot and static geography; filtering, mapping and savings simulations remain local. No dedicated analytical server or runtime AI calls.

## Minimal flow
1. **AWS Delta Lake / S3 (preferred):** reuse an authorized source-side query or existing monthly aggregate export; retrieve only applicable ZIP codes, segments and billing period. A controlled file export is a fallback. Do not download raw customer records.
2. **Monthly processor:** one Python/DuckDB batch validates and reconciles aggregates, derives deterministic energy/billing indicators, collects approved weather, news and program evidence, and generates bounded AI insights in an approved environment. Codex develops/maintains the pipeline; monthly inference is optional and may incur costs.
3. **Publication:** validate privacy, schema, financial inputs, insight sources and human approval. Publish immutable versioned district-month.json snapshots and an approved current-version pointer; retain the last approved snapshot if refresh fails.
4. **Microsites:** one shared template, district configuration and static GeoJSON. Generate district-specific sites on existing authenticated internal hosting. Each site loads only its authorized district snapshot. No API or database is required at runtime.
5. **SAP API (future alternative):** an authorized aggregate-only API may trigger an on-demand insight refresh, subject to separate security, latency, cost and governance review. It is not a live feature or a direct browser-to-SAP connection.

## Security boundary
- Source-side aggregation; no identifiers, addresses, individual bills or customer-level records leave the restricted source.
- Least-privilege read-only retrieval, temporary credentials or approved secret storage, encrypted transfer and protected staging.
- Apply approved minimum cohort and complementary suppression rules, including cross-month reconstruction risks, before AI or publication. Aggregates are not automatically anonymous.
- AI receives only approved sanitized metrics and contextual evidence; no source credentials or direct enterprise access. Treat retrieved content as untrusted; validate factual claims and source dates.
- Corporate SSO and Energy Efficiency authorization protect HTML **and every JSON/GeoJSON URL**. Internal networking alone is not authentication. Use HTTPS, approved retention and audit logs. Avoid external basemap requests unless explicitly approved.
- Separate private client implementation from public synthetic Princeton demo and its immutable release tag. No real customer data in public GitHub or GitHub Pages.

## Snapshot contract
One district/month snapshot contains district ID, billing period, currency, data version, provenance, ZIP/segment aggregates (customer count, energy, billing, avoidable energy cost, rated/unrated energy), privacy status and approved intelligence notes. Preserve exact decimals and existing financial validation. No AI-generated financial operands. Suppressed values must not be recoverable from other published totals.

## Pilot scope and decisions
Start with a few districts (illustratively three), one shared codebase, one supervised monthly job and existing corporate hosting. Add a scheduler only after the process is stable. No new persistent backend, API gateway, database or AI agent required. Validate source export, access controls, historical data and AI policy with customer IT. Savings are hypothetical, not guaranteed; weather/news associations are hypotheses, and programs require eligibility checks.

## Existing implementation
See [current architecture](architecture.md), [decision support](decision-support.md), [functional calculations](functional-calculations.md) and [IP governance](intellectual-property.md). This document is a future proposal only; v1.0.0 production is unchanged.
