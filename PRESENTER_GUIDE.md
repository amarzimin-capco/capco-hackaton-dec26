# ISSB Compass v3 presenter’s guide

The demo shows how a reporting team can use one canonical loan model for two illustrative extracts and see exactly which data needs to be supplied. Run the [README setup and launch commands](README.md#local-setup) before presenting.

## Three-minute walkthrough

| Time | What to show | What to say |
| --- | --- | --- |
| 0:00–0:30 | **Legacy data.** Show the two source cards and previews, including the mixed emissions units. | “Twelve financial loans account for £1.5m. We have eleven sustainability records. One loan has no emissions record, and one has a blank Scope 3 value.” |
| 0:30–1:25 | **Standardised model.** Follow the diagram. Use `005` for conversion, then `002` for the left join. Open **Canonical records and original schemas** if time permits. | “The catalogue defines the target and the rules produce these values. For loan 005, 26,000 kg becomes 26.0 tonnes. The left join keeps loan 002’s £200,000 balance and exposes the gap.” |
| 1:25–1:55 | **Gap & automation.** Show both loan gaps and the scope-completeness chart. Select **Review** under **Mapping action**. | “Loan 002 needs an entire record. Loan 007 needs Scope 3. Together they affect £300,000. We automate matching and conversion, while data owners supply the missing values and reporting owners review the evidence and methodology.” |
| 1:55–2:35 | **Reporting.** Show the four charts. Select **Industrial machinery** and scroll to its contributing loans. | “The total is £1.5m, with £1.2m covered, 80.0% exposure coverage and 672.0 tonnes supplied. Machinery’s £600,000 traces to FIN-2026-001, FIN-2026-002 and FIN-2026-003.” |
| 2:35–3:00 | Return to **All manufacturing**. Turn on **Simulate supplied missing data**, show the comparison, and choose **Reset to baseline**. | “Hypothetical inputs raise coverage to 100.0% and supplied emissions to 842.0 tonnes. Gross exposure is £1.5m in both views. The higher total reflects added data. Standardise once, report from one shared model.” |

## Fallback without the live app

1. Open the [financial CSV](data/ifrs_legacy_financials.csv), [sustainability CSV](data/issb_legacy_sustainability.csv) and [target catalogue](data/target_reporting_model.json). Show how the two files use the same loan ID. Find `005`, whose scopes of 26,000 / 5,000 / 55,000 kgCO₂e become 26.0 / 5.0 / 55.0 tCO₂e. Show `001` with a valid zero for Scope 2.
2. Find `002` only in the financial CSV. Find `007` in both files with 20.0 and 6.0 tCO₂e supplied and Scope 3 blank. The left join retains £1.5m. An inner join would keep £1.3m and hide the £200,000 unmatched loan. The partial loan would still match.
3. Use the figures below. The baseline scope totals are 193.0 / 46.0 / 433.0 tCO₂e. The simulation supplies 30.0 / 10.0 / 60.0 via `SIM-2026-002` and 44.0 for Scope 3 via `SIM-2026-007`, with the original Scope 1 and 2 for `007` retained.

| View | Gross exposure | Covered exposure | Exposure coverage | Supplied emissions | Gaps |
| --- | ---: | ---: | ---: | ---: | ---: |
| All manufacturing, baseline | £1,500,000 | £1,200,000 | 80.0% | 672.0 tCO₂e | 2 |
| Industrial machinery, baseline | £600,000 | £400,000 | 66.7% | 207.0 tCO₂e | 1 |
| Automotive components, baseline | £300,000 | £200,000 | 66.7% | 132.0 tCO₂e | 1 |
| All manufacturing, simulated | £1,500,000 | £1,500,000 | 100.0% | 842.0 tCO₂e | 0 |

## Scope and responsibilities

The prototype validates inputs, translates codes and units, matches records, reconciles exposure, detects gaps, aggregates covered inputs and shows source lineage. Stakeholders supply new emissions, verify evidence, approve methodologies and classifications, interpret the standards, and sign off any disclosures. The extracts use synthetic data, and coverage measures data completeness for the demo.

## Browser checks before presenting

1. Open a fresh tab at <http://127.0.0.1:8501>. Confirm **Legacy data** opens first and the synthetic-data note is visible. Check the flow, loan explorer and cards at presenter screen width and a narrow window.
2. Select all four examples in **Standardised model**. In **Reporting**, confirm the four chart titles, axes, legends and tooltips are legible. Filter to **Industrial machinery** and check all three financial IDs and the gap for `002`.
3. Select **Automotive components**, trace `007`, and simulate. Check that Scope 3 shows `SIM-2026-007` and Scopes 1 and 2 show `ESG-2026-007`. Confirm **Gap & automation** still shows both baseline gaps. Reset and return to **Legacy data**.

## References

These are standards references and examples of published reporting. They inform the demo’s scope and presentation. Compliance assessment is outside the scope of the demo.

- [IFRS 7 Financial Instruments: Disclosures](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-7-financial-instruments-disclosures/)
- [IFRS S2 Climate-related Disclosures](https://www.ifrs.org/issued-standards/ifrs-sustainability-standards-navigator/ifrs-s2-climate-related-disclosures/)
- [December 2025 IFRS S2 greenhouse-gas disclosure amendments](https://www.ifrs.org/content/dam/ifrs/publications/amendments/english/2025/issb-2025-1-amendments-ifrs-s2.pdf)
- [DBS Annual Report 2025, financial risk and exposure example](https://www.dbs.com/iwov-resources/images/investors/annual-report/dbs-annual-report-2025.pdf)
- [DBS Sustainability Report 2025, portfolio alignment, data coverage and IFRS S2 cross-references](https://www.dbs.com/iwov-resources/images/sustainability/reporting/pdf/web/DBS_SR2025.pdf)
