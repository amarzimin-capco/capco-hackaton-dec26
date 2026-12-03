# capco-hackaton-dec26

**ISSB Compass** is a hackathon proof of concept for comparing legacy loan data with an independent reporting model, finding gaps, and tracing two illustrative reporting extracts back to their source records.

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

Install `uv` and use Python 3.13, the version pinned in [`.python-version`](.python-version). Run these commands from the repository root to install the locked dependencies and start the local demo.

```sh
uv sync --locked
uv run --locked python -m streamlit run reporting_poc/app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

Open <http://127.0.0.1:8501> if your browser does not open automatically.

Run the unit tests and Streamlit interaction checks with:

```sh
uv run --locked python -m unittest discover -s tests -v
```

## Demo inputs and journey

The inputs describe fictional Meridian Bank UK’s 2026 GBP corporate-loan portfolio as at 30 November.

- [Financial CSV](data/ifrs_legacy_financials.csv) contains three loans, their gross exposure, legacy industry codes and source record IDs.
- [Sustainability CSV](data/issb_legacy_sustainability.csv) contains two pre-calculated financed-emissions records with source and review metadata.
- [Target catalogue](data/target_reporting_model.json) defines 24 implementation elements independently of the CSV columns.

Start in **Legacy data** to inspect the two sources. **Ideal data model** shows the proposed entities, relationships and field definitions. **Gap & automation** compares each target element with source column availability and distinct-loan completeness. The nine incomplete fields all link to missing emissions for `LN-2026-002`. **Reporting** uses one industry filter for both extracts, the gap list and source trace. See the [presenter’s guide](PRESENTER_GUIDE.md) for the three-minute walkthrough and fallback.

| View | Gross exposure | Covered exposure | Coverage | Supplied emissions | Loan gaps |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline, All | £600,000 | £400,000 | 66.7% | 100.0 tCO₂e | 1 |
| Baseline, Manufacturing | £300,000 | £100,000 | 33.3% | 60.0 tCO₂e | 1 |
| Baseline, Retail | £300,000 | £300,000 | 100.0% | 40.0 tCO₂e | 0 |
| Simulated, All | £600,000 | £600,000 | 100.0% | 200.0 tCO₂e | 0 |
| Simulated, Manufacturing | £300,000 | £300,000 | 100.0% | 160.0 tCO₂e | 0 |

The baseline scope totals are **24.0 / 4.0 / 72.0 tCO₂e**. Coverage is gross exposure with all three numeric scopes supplied divided by gross exposure in the selected view. Zero is a supplied value. A missing row or a blank scope excludes the loan from covered exposure while keeping its full balance in gross exposure. A zero denominator displays as `N/A`.

## Validation and scope

The app stops before rendering reports if a source has missing columns, blank keys, duplicate loan or source record IDs, an unknown industry code, invalid amounts, or emissions with no matching loan. The error identifies the source, field and affected value or record. Gross exposures are reconciled to the financial CSV. The scenario adds hypothetical values in memory and keeps original evidence and the baseline assessment separate.

The extracts are illustrative. The 24-field catalogue is a proposed technical model, and coverage measures data completeness for this demo. Financed-emissions calculation, evidence verification, methodology approval, regulatory interpretation and disclosure sign-off happen outside the prototype. `MFG` and `RTL` are synthetic legacy codes. Production use would require approved industry and asset-class classifications and mapping governance.

## References

These references provide standards context and published bank examples. Compliance assessment is outside the scope of the demo.

- [IFRS 7 Financial Instruments: Disclosures](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-7-financial-instruments-disclosures/)
- [IFRS S2 Climate-related Disclosures](https://www.ifrs.org/issued-standards/ifrs-sustainability-standards-navigator/ifrs-s2-climate-related-disclosures/)
- [December 2025 IFRS S2 greenhouse-gas disclosure amendments](https://www.ifrs.org/content/dam/ifrs/publications/amendments/english/2025/issb-2025-1-amendments-ifrs-s2.pdf)
- [DBS Annual Report 2025, financial risk and exposure example](https://www.dbs.com/iwov-resources/images/investors/annual-report/dbs-annual-report-2025.pdf)
- [DBS Sustainability Report 2025, portfolio alignment, data coverage and IFRS S2 cross-references](https://www.dbs.com/iwov-resources/images/sustainability/reporting/pdf/web/DBS_SR2025.pdf)
