# AGENTS.md

## Project Identity

EnergyAtlas — Territorial Energy Efficiency Intelligence.

A lightweight, static, map-centered web application developed as a practical project for the Codex Solutions Practitioner learning journey.

## Source of Truth

Follow `docs/project-brief.md` and its approved amendments, including `docs/project-brief-amendment-a01.md`. An approved amendment governs the requirements it revises.

Preserve approved requirements and architectural decisions. Report conflicts before changing them.

## Engineering Principles

- Keep the solution small, readable, and maintainable.
- Prefer simplicity over architectural sophistication.
- Implement only what the current stage requires.
- Avoid speculative features and premature abstractions.
- Use US English for code, comments, documentation, and interface labels.
- Prefer deterministic and reproducible processing.

## Architecture Constraints

- Static-first web application.
- Python and DuckDB for data processing.
- Delta Lake as the source data format.
- JSON and GeoJSON as delivery formats.
- HTML, CSS, vanilla JavaScript, and Leaflet for visualization.
- No persistent application backend.
- No heavy frontend frameworks.
- No cloud infrastructure unless explicitly approved.

Justify additional dependencies before introducing them.

## Data and Analytical Integrity

- Use synthetic customer data exclusively.
- Preserve postal codes as strings.
- Expose only aggregated data to the browser.
- Validate source schemas and business calculations.
- Never classify high consumption as confirmed energy inefficiency.
- Clearly disclose financial simulation assumptions.
- Distinguish official geographic boundaries from proxy boundaries.

## Visual Identity

- Map First: approximately 70% map and 30% analytical panel on desktop.
- Architectural Energy Map: real geography, simplified building footprints, and fine street detail where available.
- Minimalist editorial design.
- Meaningful thematic colors and clear legends.
- Responsive, lightweight, and accessible interaction.

## Development Workflow

Work within the explicitly authorized implementation stage.

For each stage:

1. Inspect relevant project files.
2. Identify requirements, assumptions, and risks.
3. Implement the smallest complete solution.
4. Run applicable validation and tests.
5. Summarize changes, results, and unresolved issues.
6. Stop at the stage boundary for human review.

Do not automatically advance to the next stage.

## Quality Standards

- Test essential data transformations and business calculations.
- Include relevant boundary and invalid-input cases.
- Do not claim that unexecuted tests passed.
- Keep documentation synchronized with implementation.
- Avoid unrelated modifications.
- Never overwrite approved requirements without authorization.

## Security and Repository Hygiene

- Never commit secrets, credentials, or personal customer data.
- Exclude generated datasets, caches, and local environments from version control as appropriate.
- Do not publish, deploy, or push changes to a remote repository without authorization.
- Preserve existing user changes.

## Stage Completion Report

At the end of each stage, provide:

- Completed deliverables.
- Files created or modified.
- Validation commands executed.
- Actual test results.
- Assumptions and architectural decisions.
- Open issues and risks.
- Recommended next stage.

Await human approval before proceeding.
