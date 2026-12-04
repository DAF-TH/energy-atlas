# ENERGYATLAS
## Master Project Brief — v1.0

**Project:** EnergyAtlas  
**Domain:** Energy Efficiency Intelligence  
**Development Environment:** OpenAI Codex  
**Learning Context:** Codex Solutions Practitioner  
**Status:** Discovery Complete — Implementation Pending  
**Date:** December 3, 2026

---

## 1. Product Vision

EnergyAtlas is a lightweight, map-centered energy intelligence application designed to support residential energy efficiency analysis and decision-making through geographic visualization, essential consumption indicators, and interactive savings simulations.

The application transforms energy consumption and billing records into a meaningful territorial representation, allowing users to understand energy behavior across postal areas and customer segments.

**Real geography. Synthetic data. Simple architecture. Meaningful energy decisions.**

## 2. Product Objectives

- Visualize aggregated energy consumption and billing information across a real geographic territory.
- Support regional and individual postal code analysis.
- Differentiate residential and commercial customer segments.
- Provide essential energy efficiency indicators.
- Simulate potential energy and financial savings.
- Deliver an elegant, responsive, and computationally lightweight user experience.
- Demonstrate professional agent-assisted software development practices using Codex.

## 3. Product Design Principles

### 3.1 Simplicity First

Prioritize a small, understandable, maintainable application over unnecessary architectural sophistication.

### 3.2 Map First

Geographic visualization is the primary product capability rather than a secondary dashboard component.

### 3.3 Visual Intelligence

Use meaningful colors, geographic context, typography, charts, and architectural elements to communicate information intuitively.

### 3.4 Static First

The initial application must operate without a persistent application backend, database server, or cloud infrastructure.

### 3.5 Progressive Evolution

The architecture must support future extensions without implementing them prematurely.

### 3.6 Responsible Energy Analysis

High energy consumption must not automatically be classified as energy inefficiency.

Savings simulations must be presented as hypothetical scenarios rather than guaranteed outcomes.

## 4. Target Users

### Primary Users

Energy Efficiency Specialists responsible for:

- Understanding territorial energy consumption.
- Identifying areas that may require further assessment.
- Comparing residential and commercial energy demand.
- Evaluating hypothetical consumption reduction scenarios.
- Communicating findings through geographic visualization.

### Future Users

Marketing analysts, energy advisors, business intelligence specialists, and strategic planning teams.

Marketing-specific features are outside the initial MVP scope.

## 5. MVP Functional Scope

### FR-01 — Regional Energy Overview

Display aggregated energy indicators for a selected region containing at least four postal areas.

### FR-02 — Postal Code Selection

Allow users to select an individual postal area or display the entire pilot region.

### FR-03 — Customer Segment Filtering

Support the following initial filters:

- All customers
- Residential
- Commercial

Industrial customers must remain supported by the underlying data contract but are not required in the initial pilot dataset.

### FR-04 — Essential Energy KPIs

Display:

- Total energy consumption in kWh or MWh.
- Total billed amount in the configured currency.
- Number of distinct billed customers.

All indicators must respond consistently to active filters.

### FR-05 — Geographic Energy Visualization

Display real geographic context, including available streets, geographic boundaries, and building footprints.

Allow users to visualize postal areas by:

- Energy consumption.
- Billed amount.
- Customer count.

Provide a clearly identified legend and measurement units.

### FR-06 — Compact Visual Analytics

Provide lightweight charts to communicate:

- Energy distribution by postal area.
- Consumption distribution by customer segment.

Charts must update consistently with the selected filters.

### FR-07 — Energy Savings Simulator

Allow users to define a hypothetical energy consumption reduction percentage.

Display:

- Estimated energy savings.
- Estimated remaining consumption.
- Estimated financial savings when a valid avoidable energy rate is available.
- Estimated remaining billing amount under the stated scenario assumptions.

The simulation must respond to the selected postal area and customer segment.

### FR-08 — Data Processing

Read a local Delta Lake table, validate its contents, aggregate records, and export a browser-compatible analytical dataset.

### FR-09 — Data Transparency

Clearly identify:

- Synthetic data status.
- Billing period.
- Currency.
- Geographic data source.
- Simulation assumptions.

## 6. Pilot Territory

### Pilot Scenario

Residential Energy District.

### Geographic Characteristics

- Real urban geography.
- At least four neighboring postal areas.
- Predominantly residential activity.
- Supporting small commercial establishments.
- Recognizable street network.
- Geographic boundaries suitable for lightweight visualization.

### Initial Dataset — Proposed Defaults

- Approximately 1,000 synthetic customers.
- 85% residential customers.
- 15% commercial customers.
- One monthly billing period.
- Configurable postal code allocation.
- Reproducible synthetic data generation.

The final city, postal codes, currency, and geographic data source must be confirmed during geographic data feasibility assessment.

Geographic proxy boundaries must be explicitly identified if official postal polygons are unavailable.

## 7. Solution Architecture

### Architecture Pattern

Static Analytical Web Application.

### Data Flow

1. Generate a synthetic energy billing Delta Lake table.
2. Read and validate the table using Python and DuckDB.
3. Aggregate data by postal code and customer segment.
4. Export aggregated analytical data as JSON.
5. Prepare lightweight geographic data as GeoJSON.
6. Load both datasets into a static web application.
7. Perform filtering, visualization, and savings simulations in the browser.

### Technology Stack

- Development agent: OpenAI Codex.
- Data processing: Python.
- Analytical engine: DuckDB.
- Source data format: Delta Lake.
- Analytical delivery format: JSON.
- Geographic delivery format: GeoJSON.
- User interface: HTML5, CSS, and vanilla JavaScript.
- Geographic visualization: Leaflet.
- Chart visualization: lightweight SVG or equivalent minimal implementation.
- Version control: Git.
- Testing: Pytest and targeted browser validation.
- Local execution: lightweight HTTP server.

Dependency selection and version compatibility must be validated before implementation.

No React, persistent backend, Spark cluster, container orchestration, or cloud services are required for the initial MVP.

## 8. Data Contract

### Source Table: energy_billing

Grain: one customer billing record per monthly billing period.

| Field | Type | Description |
|---|---|---|
| customer_id | String | Synthetic customer identifier |
| postal_code | String | Postal code preserving leading zeros |
| customer_segment | String | Residential, Commercial, or Industrial |
| billing_period | Date | Monthly billing reference |
| consumption_kwh | Decimal | Billed energy consumption |
| bill_amount | Decimal | Total billed amount |
| currency | String | ISO currency code |
| avoidable_rate_per_kwh | Decimal, nullable | Estimated avoidable energy cost per kWh |

### Data Validation Rules

- Customer identifiers must not be empty.
- Postal codes must match the configured pilot territory.
- Customer segments must belong to the supported classification.
- Duplicate customer-period records must be rejected.
- Consumption and billing amounts must be nonnegative for the synthetic MVP.
- Billing periods must be consistent.
- Currency must be consistent throughout the pilot dataset.
- Missing avoidable rates must not be silently replaced with total effective billing rates.

### Geographic Dataset

Each postal area must include:

- Postal code identifier.
- Geographic name or label.
- Polygon or MultiPolygon geometry.
- Geographic source reference.
- Boundary classification: official or proxy.

Geographic data must use a consistent coordinate reference suitable for web mapping.

## 9. Business Calculation Rules

### Total Energy Consumption

Sum of consumption_kwh across filtered records.

### Total Billing

Sum of bill_amount across filtered records.

### Total Customers

Distinct count of customer_id across filtered records.

### Estimated Energy Savings

Total filtered energy consumption multiplied by the selected reduction percentage.

### Remaining Consumption

Total filtered consumption minus estimated energy savings.

### Estimated Financial Savings

Sum of individual energy savings multiplied by their corresponding avoidable energy rates.

When the required rates are unavailable, financial savings must be identified as unavailable or calculated using an explicitly configured hypothetical rate.

The simulation must not automatically assume that all electricity bill components decrease proportionally with consumption.

Fixed charges, demand charges, tariff changes, and other non-avoidable components are outside the initial simulation model.

## 10. User Experience and Visual Design

### Design Identity

Architectural Energy Map.

### Visual Composition

Approximately 70% geographic visualization and 30% analytical panel on desktop displays.

### Geographic Style

- Two-dimensional top-down representation.
- Real street network.
- Simplified architectural building footprints where available.
- Clear postal area boundaries.
- Restrained thematic color overlays.
- Minimal labels.
- Legible geographic hierarchy.

### Visual Language

- Editorial architectural aesthetic.
- Clean typography.
- Generous negative space.
- Minimal interface components.
- No unnecessary navigation menus.
- No decorative animation.
- No three-dimensional rendering.

### Initial Color Palette

- Ivory: #F2F0E7
- Stone: #CDD2C9
- Moss: #788C69
- Ochre: #C5AD76
- Terracotta: #B87960
- Charcoal: #303A34

The thematic color scale must represent the selected metric rather than an unverified classification of energy efficiency.

Do not rely exclusively on color to communicate values.

### Interaction Model

- Select a postal area through the map or filter control.
- Select a customer segment.
- Select the geographic metric.
- Adjust the savings simulation percentage.
- Update all dependent indicators consistently.
- Reset filters to the regional overview.

The interface must remain usable on smaller screens through a responsive stacked layout.

## 11. Nonfunctional Requirements

### NFR-01 — Lightweight Execution

Avoid unnecessary dependencies and resource-intensive rendering.

### NFR-02 — Responsiveness

Filter changes and savings calculations should feel immediate.

### NFR-03 — Maintainability

Separate data ingestion, aggregation, geographic preparation, business calculations, and visual presentation.

### NFR-04 — Reproducibility

Synthetic data must be generated using a documented, configurable random seed.

### NFR-05 — Data Privacy

Use exclusively synthetic customer-level data during the MVP.

Expose only aggregated analytical information to the browser.

### NFR-06 — Transparency

Document calculation assumptions, data limitations, and geographic sources.

### NFR-07 — Accessibility

Maintain readable typography, sufficient contrast, labeled controls, and accessible alternatives to color-based information.

### NFR-08 — Portability

The application must be executable locally without requiring a cloud account or external analytical infrastructure.

## 12. Out of Scope

The initial MVP explicitly excludes:

- Real customer billing data.
- Individual household identification.
- Historical time-series analysis.
- Predictive energy models.
- Artificial intelligence recommendations.
- Marketing campaign management.
- Real-time smart meter integration.
- Industrial-specific tariff modeling.
- Authentication and authorization.
- Persistent application backend.
- Three-dimensional geographic rendering.
- Production cloud deployment.

## 13. Implementation Roadmap

### Stage 00 — Project Foundation

Establish the repository, AGENTS.md, development instructions, project documentation, architectural decisions, and testing strategy.

### Stage 01 — Synthetic Data Foundation

Generate the synthetic Delta Lake table.

Validate source records, schema, dataset consistency, and reproducibility.

### Stage 02 — Analytical Processing

Implement DuckDB ingestion, aggregation, JSON export, and business calculation tests.

### Stage 03 — Geographic Foundation

Select the pilot territory.

Validate postal area availability, geographic sources, attribution requirements, and geometry accuracy.

Prepare lightweight geographic assets.

### Stage 04 — Visual Prototype

Implement the Map First interface, architectural map, essential indicators, filters, and compact charts.

### Stage 05 — Decision Support

Implement and validate the interactive energy savings simulator.

Integrate all components into a consistent user experience.

### Stage 06 — Quality and Delivery

Perform functional, analytical, geographic, visual, accessibility, and performance checks.

Finalize documentation, screenshots, and the demonstration workflow.

## 14. Acceptance Criteria

The MVP is considered complete when:

- A valid synthetic Delta Lake table can be generated reproducibly.
- The data processing pipeline produces validated aggregated JSON.
- At least four real geographic postal areas or explicitly documented proxy areas are displayed.
- Regional and individual postal code selection work correctly.
- Residential and commercial filtering works correctly.
- All essential KPIs reconcile with the source dataset.
- Geographic visualization and analytical charts remain synchronized.
- Savings simulations produce mathematically correct results.
- Financial savings assumptions are visible.
- Customer-level records are not exposed to the browser.
- The application runs locally without a persistent application backend.
- Automated tests cover the essential business calculations.
- Geographic data sources and attribution are documented.
- The Map First visual identity is preserved.
- Setup and execution instructions are complete.

## 15. Codex Development Governance

Codex must operate as a collaborative engineering agent rather than an unrestricted autonomous developer.

For every implementation stage:

1. Review the approved project requirements.
2. Inspect the current repository.
3. Propose a concise implementation plan.
4. Identify assumptions and dependencies.
5. Implement only the approved stage.
6. Run relevant tests and validation checks.
7. Report modified files and results.
8. Identify unresolved risks or deviations.
9. Request approval before advancing to the next stage.

Do not introduce architectural complexity or new dependencies without justification.

Do not modify approved business requirements without explicit authorization.

Do not claim successful validation unless the corresponding checks have been executed.

## 16. Definition of Success

EnergyAtlas must demonstrate that a small, thoughtfully designed application can transform energy billing records into meaningful territorial intelligence without requiring a complex technology stack.

The final product should be easy to understand, easy to execute, visually distinctive, analytically reliable, and suitable for a professional demonstration of Codex-assisted software engineering.

**Small application. Professional engineering. Meaningful visualization.**

---

End of Master Project Brief v1.0
