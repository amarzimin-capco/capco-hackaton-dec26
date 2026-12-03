# capco-hackaton-dec26
Hackathon mini project

## Use Case 02 | ISSB – Standardised Data Models

#### Goal 

Can we use synthetic data and standardised IFRS/ISSB data models to demonstrate a simpler, more transparent approach to regulatory reporting?

#### Background

Large financial institutions, particularly banks, must comply with IFRS (International Financial Reporting Standards) to ensure accurate, transparent and auditable financial reporting. This also extends to sustainability disclosures through the ISSB (International Sustainability Standards Board).

While these standards define reporting requirements, many institutions rely on complex, legacy financial data models and established internal reporting processes that do not directly align with external standards.

The challenge is to develop a proof of concept that uses synthetic data to visualise an ideal, standards-aligned reporting model, compare it against legacy data structures and identify gaps and automation opportunities. The potential outcome is an interactive reporting and gap-analysis prototype.

#### Key pain points to address

- Legacy data complexity: fragmented, inconsistent models shaped by historical practice

- Regulatory alignment gaps when mapping internal data to IFRS and ISSB requirements

- Manual effort translating, validating and reconciling data for external reporting

- Limited transparency on gaps and missing data needed for auditable reporting

- Bespoke reporting processes that create duplication and barriers to standardisation

## Local setup

With `uv` installed, run these commands from the repository root:

```sh
uv sync --locked
uv run --locked python -m reporting_poc.app
```

The entry point prints a startup message. The `reporting_poc` package contains placeholders for synthetic data, legacy and standards-aligned models, mapping, validation and reconciliation, and gap analysis.
