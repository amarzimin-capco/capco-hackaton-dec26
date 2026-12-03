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

ISSB Compass v3 uses one fictional Meridian Bank UK Manufacturing portfolio as at 30 November 2026. The four sub-sectors are Industrial machinery, Metals and fabricated products, Automotive components, and Packaging and materials. The codes and breakdowns are illustrative.

- [Financial CSV](data/ifrs_legacy_financials.csv) contains 12 funded GBP corporate loans with gross exposure, legacy sub-sector codes, maturity dates and source IDs.
- [Sustainability CSV](data/issb_legacy_sustainability.csv) contains 11 pre-calculated financed-emissions records. Two use kgCO₂e. Loan `LN-2026-002` has no record, and `LN-2026-007` has a blank Scope 3 cell.
- [Target catalogue](data/target_reporting_model.json) independently defines 27 elements, including the manufacturing sub-sector, maturity date and original emissions unit.

Start in **Legacy data** to inspect the raw extracts. **Standardised model** follows the inputs through the rules into one canonical row per loan. In the explorer, use `005` for unit conversion, `001` for a valid zero, `002` for a missing record and `007` for a partial record. The left join retains 12 loans and £1.5m. An inner join would retain 11 and £1.3m.

**Gap & automation** distinguishes structural availability, loan-level completeness and evidence review. **Reporting** applies one sub-sector filter to both extracts, the four charts, the gap list and the loan trace. See the [presenter’s guide](PRESENTER_GUIDE.md) for the three-minute walkthrough, browser checks and fallback.

## Expected results

| Baseline selection | Loans complete | Gross exposure | Covered exposure | Uncovered exposure | Exposure coverage | Supplied emissions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| All manufacturing | 10/12 | £1,500,000 | £1,200,000 | £300,000 | 80.0% | 672.0 tCO₂e |
| Industrial machinery | 2/3 | £600,000 | £400,000 | £200,000 | 66.7% | 207.0 tCO₂e |
| Metals and fabricated products | 3/3 | £350,000 | £350,000 | £0 | 100.0% | 234.0 tCO₂e |
| Automotive components | 2/3 | £300,000 | £200,000 | £100,000 | 66.7% | 132.0 tCO₂e |
| Packaging and materials | 3/3 | £250,000 | £250,000 | £0 | 100.0% | 99.0 tCO₂e |

Baseline scope totals are **193.0 / 46.0 / 433.0 tCO₂e**. The 11 matched records yield 10 complete loans. Scope 1 and Scope 2 each have 11 supplied values, and Scope 3 has 10. The two affected loans account for £300,000 in uncovered exposure.

**Simulate supplied missing data** adds all three scopes (30.0 / 10.0 / 60.0 tCO₂e) to `002` and only Scope 3 (44.0 tCO₂e) to `007`. The original scopes and source evidence remain available in the trace. With **All manufacturing** selected, the simulation reaches **12/12 complete loans, 100.0% exposure coverage and 842.0 tCO₂e** at £1.5m gross exposure. Reset returns Reporting to the original values. Legacy data, Standardised model and Gap & automation show the original baseline throughout.

## Validation and scope

Exposure coverage divides gross exposure for loans with all three numeric scopes by all gross exposure in the selection. Zero counts as supplied. Partial scopes remain visible at loan level. Complete-case emissions totals include only covered loans. A zero exposure denominator or a selection with no covered emissions displays as unavailable for the affected measure.

The app reconciles the row count and gross exposure to the financial CSV. It stops before reporting on invalid columns, blank or duplicate keys, unmatched emissions IDs, invalid amounts, unknown codes or units, or mismatched reporting context. Errors identify the source, field and affected value or record.

The extracts are illustrative. The catalogue is a proposed technical model. Financed-emissions calculation, evidence verification, methodology approval, regulatory interpretation and disclosure sign-off happen outside the prototype. Production use requires approved industry and asset-class classifications.

## References

These references provide standards context and published bank examples. Compliance assessment is outside the scope of the demo.

- [IFRS 7 Financial Instruments: Disclosures](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-7-financial-instruments-disclosures/)
- [IFRS S2 Climate-related Disclosures](https://www.ifrs.org/issued-standards/ifrs-sustainability-standards-navigator/ifrs-s2-climate-related-disclosures/)
- [December 2025 IFRS S2 greenhouse-gas disclosure amendments](https://www.ifrs.org/content/dam/ifrs/publications/amendments/english/2025/issb-2025-1-amendments-ifrs-s2.pdf)
- [DBS Annual Report 2025, financial risk and exposure example](https://www.dbs.com/iwov-resources/images/investors/annual-report/dbs-annual-report-2025.pdf)
- [DBS Sustainability Report 2025, portfolio alignment, data coverage and IFRS S2 cross-references](https://www.dbs.com/iwov-resources/images/sustainability/reporting/pdf/web/DBS_SR2025.pdf)
