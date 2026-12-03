# Hackathon demo guide

**Opening line.** “The lending team and the sustainability team start with separate files. We’ll use the same loan records to produce two reports and show exactly where the sustainability data runs out.”

## Three-minute walkthrough

| Time | On screen | What to say |
| --- | --- | --- |
| 0:00–0:45 | Open **Trace the source records** with **All industries** selected. Point out `facility_no` in the loan file, `loan_ref` in the emissions file, and `MFG` in the loan file. | “The two extracts use different column names for the same loan ID. The app joins on that ID and translates `MFG` to Manufacturing. The shared loan record keeps the filenames and IDs behind it.” |
| 0:45–1:45 | Return to the IFRS 7 and IFRS S2 summaries. Show the totals and select **Manufacturing**. | “The loan report shows £300,000 of manufacturing exposure. Only £100,000 has emissions data, so the climate report shows 33.3% coverage in this industry. For the whole portfolio, £400,000 of £600,000 is covered.” |
| 1:45–3:00 | Open **Data gaps** and trace **L002** to the loan extract and the shared model. | “L002 has a £200,000 balance and no matching emissions record. It stays in the loan exposure report. The app flags the amount and tells the reporting team which data to request. The join, totals and checks run automatically each time the data is loaded.” |

## Fallback if the live app is unavailable

Show the two input files directly. Match `L001` and `L003` across the files, then point out that `L002` occurs only in the loan file. Use this table to walk through the same figures. Coverage is the drawn balance of loans with all three emissions figures divided by total drawn balance in the view.

| View | Drawn exposure | Exposure with emissions | Coverage | Exposure missing emissions |
| --- | ---: | ---: | ---: | ---: |
| All industries | £600,000 | £400,000 | 66.7% | £200,000 |
| Manufacturing | £300,000 | £100,000 | 33.3% | £200,000 |
| Retail | £300,000 | £300,000 | 100.0% | £0 |

The available financed emissions figures total 30, 6 and 9 tonnes of CO₂ equivalent for borrower scopes 1, 2 and 3 respectively. The inputs are [the loan extract](../data/legacy_loans.csv) and [the emissions extract](../data/legacy_emissions.csv).

## Source notes

The demo uses fictional 2026 drawn commercial loans in GBP and pre-calculated financed emissions. Both views are illustrative extracts. The IFRS S2 example uses the original requirements for its 2026 period. [IFRS S2 amendments and effective date](https://www.ifrs.org/content/dam/ifrs/supporting-implementation/ifrs-s2/s2-targeted-amendments-at-a-glance.pdf)

- **Loan exposure by industry.** IFRS 7 paragraph 34 and application guidance B8 inform the concentration view. DBS provides a published example of drawn loan exposure by industry. [IFRS 7](https://www.ifrs.org/content/dam/ifrs/publications/pdf-standards/english/2021/issued/part-a/ifrs-7-financial-instruments-disclosures.pdf?bypass=on#page=44) · [DBS Annual Report 2025, p. 83](https://www.dbs.com/annualreports/2025/i/pdf/dbs-ar-2025.pdf#page=43)
- **Financed emissions and coverage.** IFRS S2 paragraph B62 informs the commercial banking example. The ISSB taxonomy provides terminology, and the DBS report illustrates how a bank presents sector-level climate metrics. [IFRS S2](https://www.ifrs.org/issued-standards/ifrs-sustainability-standards-navigator/ifrs-s2-climate-related-disclosures/) · [ISSB taxonomy](https://www.ifrs.org/issued-standards/ifrs-sustainability-taxonomy/ifrs-sustainability-disclosure-taxonomy-2024/) · [DBS Sustainability Report 2025, p. 41](https://www.dbs.com/annualreports/2025/i/pdf/DBS_SR2025.pdf#page=41)
