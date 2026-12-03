# ISSB Compass presenter’s guide

The audience is the hackathon judging panel. The demo shows how a reporting team can turn two legacy extracts into a shared loan model, quantify what is missing, and trace two illustrative outputs to the original records.

## Three-minute walkthrough

| Time | What to show | What to say |
| --- | --- | --- |
| 0:00–0:35 | **Legacy data**. Open each source profile. Point to `MFG` and `RTL`, then find `LN-2026-002` in the financial records. | “Three financial records cover £600,000. The sustainability file has two records. One £200,000 loan has no matching emissions record.” |
| 0:35–1:05 | **Ideal data model**. Show the model relationships and filter the 24-element catalogue to **Lineage**. | “We define the target first. Borrower, loan and emissions information feed one shared model. It retains the original source IDs and applies rules to measure completeness.” |
| 1:05–1:45 | **Gap & automation**. Select **Only fields with missing records**, then filter to **Review**. Point to the automation matrix. | “All mapped columns exist. Nine fields are incomplete because one loan is missing an emissions record. We can automate the checks, but the reporting owner still needs to obtain that record and review the evidence and method.” |
| 1:45–2:30 | **Reporting**. Start with **All**, then choose **Manufacturing**. Show the two financial source IDs and select `LN-2026-002` under **Loan to trace**. | “The baseline has £600,000 of exposure, £400,000 covered, 66.7% coverage and 100.0 tonnes of supplied financed emissions. Manufacturing has £300,000 exposure and £100,000 covered. The £300,000 traces to FIN-2026-001 and FIN-2026-002.” |
| 2:30–3:00 | Return to **All**, turn on **Simulate supplying the missing record**, and select `LN-2026-002`. Show the hypothetical ID, then choose **Reset to baseline**. | “Hypothetical record SIM-2026-002 adds 30.0, 10.0 and 60.0 tonnes across the three scopes. Exposure stays at £600,000, coverage reaches 100.0%, and supplied emissions reach 200.0 tonnes. The higher total reflects added information. The original evidence gap is still visible in the baseline assessment.” |

## What the demo automates

- Validates source schemas, keys, duplicates and data values before reporting.
- Translates legacy industry codes and joins the sources on loan ID.
- Detects and quantifies gaps, calculates coverage, and aggregates and reconciles the extracts.
- Traces totals to the contributing canonical loans and original source records.

The reporting team and its data providers supply the financed-emissions calculations, approve the methodology, verify evidence, govern industry and asset-class classifications, interpret the applicable standards and sign off published disclosures. This demo uses synthetic data and illustrative extracts. Compliance assessment is outside scope.

## Fallback without the live app

Open the [financial CSV](data/ifrs_legacy_financials.csv), [sustainability CSV](data/issb_legacy_sustainability.csv), and [target catalogue](data/target_reporting_model.json). Match `LN-2026-001` and `LN-2026-003` across the sources. Show the unmatched `LN-2026-002`, then use the table to walk through the same outcomes.

| View | Gross exposure | Covered exposure | Coverage | Supplied emissions | Loan gaps |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline, All | £600,000 | £400,000 | 66.7% | 100.0 tCO₂e | 1 |
| Baseline, Manufacturing | £300,000 | £100,000 | 33.3% | 60.0 tCO₂e | 1 |
| Baseline, Retail | £300,000 | £300,000 | 100.0% | 40.0 tCO₂e | 0 |
| Simulated, All | £600,000 | £600,000 | 100.0% | 200.0 tCO₂e | 0 |
| Simulated, Manufacturing | £300,000 | £300,000 | 100.0% | 160.0 tCO₂e | 0 |

For the Manufacturing trace, add **FIN-2026-001 (£100,000)** and **FIN-2026-002 (£200,000)**. The first has original emissions record **ESG-2026-001**, including a supplied Scope 2 value of **0.0**. The second has no original emissions record. The original portfolio has **24.0 / 4.0 / 72.0 tCO₂e** across the three scopes.

## Browser checks before presenting

1. Follow the [README launch commands](README.md#local-setup), then open a fresh browser tab at <http://127.0.0.1:8501>. Confirm **Legacy data** opens first and the disclaimer is visible.
2. Open the other tabs in sequence. Check that the 24-element catalogue and mapping tables scroll, the filter controls remain usable, and the Reporting charts are legible at the screen-sharing width.
3. Filter Reporting to **Manufacturing** and check that both financial IDs and the £200,000 gap are visible. Select `LN-2026-002`, simulate, and verify the original emissions panel still shows no match while the canonical panel shows `SIM-2026-002`. Check **Gap & automation** still shows the baseline gap. Reset the simulation and return to **Legacy data**.

## References

These are standards references and examples of published reporting. They inform the demo’s scope and presentation. Compliance assessment is outside the scope of the demo.

- [IFRS 7 Financial Instruments: Disclosures](https://www.ifrs.org/issued-standards/list-of-standards/ifrs-7-financial-instruments-disclosures/)
- [IFRS S2 Climate-related Disclosures](https://www.ifrs.org/issued-standards/ifrs-sustainability-standards-navigator/ifrs-s2-climate-related-disclosures/)
- [December 2025 IFRS S2 greenhouse-gas disclosure amendments](https://www.ifrs.org/content/dam/ifrs/publications/amendments/english/2025/issb-2025-1-amendments-ifrs-s2.pdf)
- [DBS Annual Report 2025, financial risk and exposure example](https://www.dbs.com/iwov-resources/images/investors/annual-report/dbs-annual-report-2025.pdf)
- [DBS Sustainability Report 2025, portfolio alignment, data coverage and IFRS S2 cross-references](https://www.dbs.com/iwov-resources/images/sustainability/reporting/pdf/web/DBS_SR2025.pdf)
