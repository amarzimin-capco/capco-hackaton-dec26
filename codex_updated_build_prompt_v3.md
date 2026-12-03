# Codex task: ISSB Compass v3 — visual data standardisation and deeper Manufacturing reporting

Repository: https://github.com/amarzimin-capco/capco-hackaton-dec26/tree/dev

## Objective and scope

Upgrade the existing hackathon application in place on `dev`. The core objective is to use synthetic data to visualise a proposed standards-aligned reporting model, compare it with legacy data structures, and identify gaps and automation opportunities. The reporting page proves that the shared model works; it is not the primary product.

Make three changes:
1. Rename **Ideal data model** to **Standardised model** and make it a visual, interactive explanation of how raw legacy data becomes canonical data, not a static ERD or dictionary.
2. Focus the entire default demo on **one industry: Manufacturing**, with four manufacturing sub-sectors, more loan-level data, more meaningful transformations and two distinct emissions gaps.
3. Make **Reporting** a graphical, drillable view of financial exposure and supplied financed emissions, using the same canonical model for both illustrative extracts.

Keep two input CSVs, one independent target catalogue, one canonical processing pipeline and one Streamlit page with four tabs: **Legacy data | Standardised model | Gap & automation | Reporting**. No new external data, APIs, AI agents, authentication, additional industries, accounting engines or asset classes. Keep it hackathon-sized.

Use the labels **Illustrative IFRS 7 exposure extract** and **Illustrative IFRS S2 financed-emissions extract**. This is a data standardisation and gap-analysis proof of concept, not an official IFRS schema, a complete disclosure or compliance assessment. Financed emissions are pre-calculated synthetic inputs: the pipeline normalises units, validates, maps and aggregates them; it does not attribute or calculate emissions from borrower emissions. Complete-case data coverage is a prototype metric, not a regulatory compliance score. All sub-sector codes and classifications are illustrative, not GICS or another official industry taxonomy.

## 0. Inspect the repository and protect existing work

- Inspect `git status`, branch, recent changes, `pyproject.toml`, `uv.lock`, current Streamlit entry point, source loaders, schema/catalogue, tests and fixture paths before editing.
- Stay on the existing `dev` branch/working tree. Do not reinitialise, reset, discard, overwrite unrelated work, create an unnecessary second app or push without instruction. If not on `dev`, inspect changes before switching; do not destroy local edits.
- Reuse working pipeline, domain models, controls and UI components. Update the old three-loan fixture to the richer v3 demo explicitly; retain old fixture as a regression fixture where practical, but do not mix the old figures with the new default portfolio. Update README, tests, labels and presenter guide consistently.
- Keep business logic outside Streamlit. Use existing libraries and `uv`; prefer existing chart support or Streamlit's native charts, or add Altair/Plotly only if needed and lock dependencies. Use integer GBP for this fixture or Decimal/integer pence for general monetary inputs, never binary floats for money calculations.
- First identify which requested functionality already exists. Implement missing pieces only. Do not let optional polish block the core demo.

## 1. Richer, deterministic two-source fixture

Replace the default demo inputs with two deterministic CSVs under the existing data directory:

- `ifrs_legacy_financials.csv` — 12 funded corporate loans, fictional Meridian Bank UK (`MBUK`), one reporting date `2026-11-30`, portfolio year `2026`, GBP, all Manufacturing.
- `issb_legacy_sustainability.csv` — 11 supplied loan-level emissions rows. Ten complete, one partial, one absent. No random data or new inputs.

Retain source filenames and unique IDs. Use the existing column conventions where feasible. Make the following precise fixture contract the source of truth, adapting the loader/mapping/tests together if raw names differ. Do not leave old and new loaders in conflict.

### Financial source

Use columns `source_file, source_record_id, bank_id, bank_name, portfolio_year, reporting_date, loan_id, borrower_id, borrower_name, legacy_industry_code, legacy_subsector_code, asset_class, gross_exposure_gbp, currency, maturity_date`. All rows have bank name `Meridian Bank UK`, asset class `Corporate loan`, industry code `MFG`, GBP, year 2026 and reporting date 2026-11-30. The amounts below are GBP (not thousands). ID convention: `LN-2026-001` through `LN-2026-012`, `FIN-2026-001` through `FIN-2026-012`, `BOR-001` through `BOR-012`. Borrower names are fictional.

| Loan suffix | Borrower name | Legacy sub-sector | Exposure GBP | Maturity date |
|---|---|---|---:|---|
| 001 | ForgeWorks Manufacturing Ltd | MCH | 100000 | 2028-06-30 |
| 002 | Precision Components Group Ltd | MCH | 200000 | 2029-11-30 |
| 003 | Northbridge Industrial Systems Ltd | MCH | 300000 | 2030-03-31 |
| 004 | Ironvale Fabrication Ltd | MET | 150000 | 2027-12-31 |
| 005 | AlloyWorks Engineering Ltd | MET | 120000 | 2028-09-30 |
| 006 | Riverton Metals Ltd | MET | 80000 | 2027-06-30 |
| 007 | Axion Drivetrain Components Ltd | AUT | 100000 | 2029-06-30 |
| 008 | Motive Parts Manufacturing Ltd | AUT | 70000 | 2027-09-30 |
| 009 | Vector Automotive Systems Ltd | AUT | 130000 | 2028-12-31 |
| 010 | ClearForm Packaging Ltd | PKG | 90000 | 2028-03-31 |
| 011 | GreenCarton Materials Ltd | PKG | 60000 | 2027-03-31 |
| 012 | Atlas Industrial Packaging Ltd | PKG | 100000 | 2030-12-31 |

Controlled mappings: `MFG -> Manufacturing`; `MCH -> Industrial machinery`; `MET -> Metals and fabricated products`; `AUT -> Automotive components`; `PKG -> Packaging and materials`. These are four sub-sectors within one industry, not four separate reporting industries. Maturity date is optional contextual financial detail for loan drill-down, not a new regulatory claim. Do not add a time-series trend: the portfolio has one reporting date.

### Sustainability source

Use `source_file, source_record_id, bank_id, portfolio_year, loan_id, emissions_reporting_year, scope_1_financed_emissions, scope_2_financed_emissions, scope_3_financed_emissions, emissions_unit, emissions_data_source, verification_status, calculation_method`. IMPORTANT: the raw scope column names must not imply tCO2e when raw values can be kgCO2e; migrate the old `_tco2e` source headers and mapping to unit-neutral names. The canonical scope columns remain `scope_1_tco2e`, `scope_2_tco2e`, `scope_3_tco2e`. Keep old loader compatibility for regression fixtures if straightforward, not at the expense of the new default. Raw units are explicitly supplied per row; accept `kgCO2e` and `tCO2e`. Convert kilograms by dividing by 1000, preserve exact numeric zero, and retain the raw unit and original values for lineage. Do not use string truthiness or `fillna(0)`.

Use `ESG-2026-<loan suffix>` as the unique source ID, `MBUK`, year 2026 and emissions reporting year 2026. For all rows, use `Illustrative - not externally verified` and `Pre-calculated financed emissions supplied to prototype` for verification and calculation method. Source labels: `Synthetic borrower disclosure`, `Synthetic ESG provider estimate`, `Synthetic sector proxy` (all are invented supplied values, not claims about actual data quality or validated estimation factors).

| Loan suffix | Raw Scope 1 | Raw Scope 2 | Raw Scope 3 | Raw unit | Source label |
|---|---:|---:|---:|---|---|
| 001 | 18 | 0 | 42 | tCO2e | Synthetic borrower disclosure |
| 002 | NO ROW | NO ROW | NO ROW | -- | -- |
| 003 | 45 | 12 | 90 | tCO2e | Synthetic borrower disclosure |
| 004 | 30 | 8 | 72 | tCO2e | Synthetic borrower disclosure |
| 005 | 26000 | 5000 | 55000 | kgCO2e | Synthetic ESG provider estimate |
| 006 | 12 | 4 | 22 | tCO2e | Synthetic sector proxy |
| 007 | 20 | 6 | NULL | tCO2e | Synthetic borrower disclosure |
| 008 | 9 | 3 | 24 | tCO2e | Synthetic ESG provider estimate |
| 009 | 24 | 7 | 65 | tCO2e | Synthetic borrower disclosure |
| 010 | 8 | 2 | 15 | tCO2e | Synthetic sector proxy |
| 011 | 5000 | 1000 | 12000 | kgCO2e | Synthetic ESG provider estimate |
| 012 | 16 | 4 | 36 | tCO2e | Synthetic borrower disclosure |

Do not write row 002 to the emissions CSV. Write a genuinely empty Scope 3 cell for 007, not the literal string NULL. The partial row remains matched and preserves its known scope values; never silently estimate its missing scope. 001's zero Scope 2 is supplied data. 005 and 011 demonstrate actual unit conversions, not hypothetical visual examples.

## 2. Standardisation pipeline and independent target model

Maintain `target_reporting_model.json` (or existing equivalent) as a versioned catalogue defined independently of source column availability. Extend the original catalogue to include `manufacturing_subsector`, `maturity_date`, and `source_emissions_unit`; update scope source mappings and conversion rules. Keep the previous core fields, definitions, grain, data types, units, reporting relevance, validations and source lineage. Document which are regulatory reporting concepts vs technical implementation fields. Do not hardcode an obsolete 24-field count or infer the target by inspecting raw columns. Derive the catalogue counts dynamically. The three additions produce 27 elements if the original 24-element catalogue is unchanged; if repo has evolved, report actual counts rather than deleting fields to match 27.

Represent the logical model with Borrower, Financial exposure, Financed emissions, Lineage and Reporting controls. Implement it as a flat canonical loan-level dataframe/model for speed (one row per loan for this single-period fixture). It is not necessary to build a database or create extra source files. Portfolio-level measures belong in derived reporting views, not repeated values intended to be summed at loan level.

Use one shared, explicit mapping catalogue/rule registry and testable deterministic transformations. The displayed mapping rule should be the same rule executed by the pipeline, or be tied to it by rule ID and tested. Avoid maintaining misleading separate hardcoded UI examples. Keep raw inputs immutable.

Required processing:
1. Profile both raw schemas and preserve source filenames/IDs and raw values.
2. Validate required columns, source record IDs, nonblank keys, supported currency, reporting year/date, industry/sub-sector codes, numeric exposure, numeric emissions when supplied, and supported units. Reject duplicate loan IDs or source record IDs in either source, orphan emissions IDs, unsupported units, unknown codes, negative or non-finite numbers. A missing emissions row or blank scope is an expected gap, not a fatal validation error. Error messages must identify source, field and offending ID/value; no misleading partial reporting after fatal error.
3. Map legacy field names and business definitions to target names; map MFG/sub-sector codes; convert kgCO2e to tCO2e; preserve zeros and nulls; preserve original source records, units and rules.
4. Left join financial to emissions on loan ID, validated one-to-one in this single-bank/year demo. Keep all 12 financial rows and reject mismatched reporting context. Never use an inner join. Keep `matched_emissions_record` separate from `is_emissions_covered`.
5. Calculate `is_emissions_covered` only when a matched record has all three valid finite scope values. Preserve partial values in canonical records; for this MVP, aggregate emissions only from fully covered loans across all scopes (label this complete-case convention and show that partial data is excluded, not zero). If a selected group has no covered loans, report emissions as unavailable, not zero. Use a safe zero-denominator policy (coverage unavailable if exposure is zero).
6. Derive covered exposure, uncovered exposure, total supplied emissions, coverage ratio, gap reason and data needed. Separate missing-row gaps from missing-scope gaps and methodology/evidence review. Include impacted loan, exposure, missing fields and required action. Human review is separate from numerical completeness: coverage does not imply verification.
7. Reconcile row counts and gross exposure totals before/after mapping. Both report extracts, charts, metrics, gaps and drill-down must derive from the same canonical subset. Never sum distinct groups with mismatched denominators; never sum overlapping gap exposures across fields.

### Explicit assessment of current versus target

For each target field, show source column(s), rule, target type/unit, structural availability, baseline completeness across 12 distinct financial loan IDs, mapping action (Reuse / Transform / Derive / Review / Missing), validation and remediation. A field can have a valid structural mapping but incomplete values. Show matched-record completeness (11/12) separately from complete three-scope coverage by loan (10/12) and exposure (80%). For example Scope 1 and 2 have 11/12 populated, Scope 3 has 10/12. Count 0 as populated. Distinguish two record-level gaps from multiple missing fields. Exclude portfolio-level derived metrics from inappropriate per-loan completeness counts; show their computability instead.

Keep methodology and verification review visible even for covered records. Mark gap resolution as automated, assisted/human review or external collection. Show which automation opportunities are implemented versus proposed: schema mapping, code/unit conversion, matching, validation, reconciliation, aggregation and lineage vs collection of new emissions, approved taxonomy and methodology/evidence sign-off.

## 3. Four-tab Streamlit user experience

Use a clean presentation-ready visual design with a clear hierarchy, consistent labels and restrained colours. The app opens on Legacy data. Header: `ISSB Compass | Meridian Bank UK | Manufacturing | 2026`. Subtitle: `From fragmented legacy data to a shared reporting model`. Persistent synthetic-data / illustrative-extract disclaimer. Use blue/neutral for financial data, teal for successfully standardised/emissions data, amber for review/transform and red for unresolved gaps; always include text labels. Avoid huge data tables as the first thing users see. Put detailed dictionaries and raw data in expanders. Render visual elements using existing native components/charts, Graphviz or simple HTML/SVG where supported, without network dependencies. All charts must read calculated data, not embedded demo totals. Provide useful mobile/small-window layout and a clear desktop projection view.

### Tab 1 — Legacy data

Lead with a two-source diagram/card layout: financial source (12 loans, GBP 1.5m), sustainability source (11 rows, 10 complete). Highlight different field names, legacy sub-sector codes, mixed units, a missing loan record and one partial record. Show raw schemas and source previews side by side; allow source inspection. Show a concise data profile and the two primary gaps. Explain why both sources are needed and why a shared model is preferable to separate manual reporting processes. Do not modify the original CSVs in the app.

### Tab 2 — Standardised model (main visual centrepiece)

Rename all user-facing references to `Ideal data model` to `Standardised model`, including navigation, headings, screenshots, README and presenter guide. Explain the distinction between an independently designed target schema and the actual populated canonical records: the target is the contract; the canonical dataset is the result. Standardisation aligns business meaning, structure, format and identifiers; it exposes rather than invents missing information.

Build the tab in this order. Visuals must be visible by default; detailed dictionaries can be expanded.

**A. Prominent left-to-right data-flow diagram**

```text
  RAW / CURRENT STATE          STANDARDISATION ENGINE           CANONICAL / TARGET STATE
  +-------------------+       +---------------------------+     +-------------------------+
  | Financial CSV     |---+   | 1. Map fields + definitions|     | Borrower / sub-sector   |
  | IDs, codes, GBP   |   +-->| 2. Normalise codes + units |---->| Exposure (GBP)          |
  +-------------------+   |   | 3. Match by loan ID        |     | Financed emissions (t)  |
  | Sustainability CSV|---+   | 4. Validate + retain gaps  |     | Controls + lineage      |
  | scopes, kg/t, null |       +---------------------------+     +-----------+-------------+
  +-------------------+                   ^                                 |
                          Independent target catalogue       +------------+------------+
                                                             | IFRS 7 | IFRS S2 | Gaps |
                                                             +--------------------------+
```

Use visually distinct lanes, arrows, short labels and a visible feedback path from validation to gaps. Illustrate the independent target catalogue as an input controlling transformation, not something reverse-engineered after the join. Show actual counts before/after: 12 financial, 11 emissions, 12 canonical loans; GBP 1.5m retained; 10 complete, 2 gaps.

**B. Interactive before → rule → after transformation explorer**

Use a small selectable set of actual loan records (default 005). Show two original source rows on the left, middle mapping cards/arrows with rule names, and the resulting canonical record on the right. Include a selector with four named examples:
- `005 — unit conversion`: MFG/MET → Manufacturing / Metals and fabricated products; raw 26,000/5,000/55,000 kgCO2e → 26/5/55 tCO2e, total 86 t; GBP 120k unchanged. Display raw and canonical values and source IDs.
- `001 — zero is valid`: raw Scope 2 = 0, canonical Scope 2 = 0, covered; industry and sub-sector standardised.
- `002 — missing record`: financial GBP 200k retained, no sustainability row, all scopes null, uncovered and flagged. Show a dashed or broken matching link, never an invented source row.
- `007 — partial record`: financial GBP 100k retained, raw Scope 1/2 retained as 20/6, Scope 3 null, uncovered for complete-case totals. Show existing match and specifically missing field.

For each selection, show the actual source-to-target mappings and relevant validation result. Use layout diagrams, paired value cards or an actual interactive flow; do not just display three long tables. Include badges/labels such as `Reuse`, `Transform`, `Derive`, `Missing`, `Review`. Explain that code translation changes representation, not exposure, and unit conversion changes representation, not physical emissions. Display raw filename and record IDs with expandable full row.

**C. Visual join and reconciliation**

Show 12 financial records → 11 matches + 1 unmatched → 12 canonical records. Break the 11 matches into 10 complete and 1 partial. Contrast left join versus inner join with a simple graphic: left join retains GBP 1.5m; inner join would retain GBP 1.3m and hide the GBP 200k no-row gap (the partial GBP 100k record would still match). Show the 1.2m covered vs 300k uncovered split after completeness validation; never equate a matched row with complete coverage. Make the financial anchor explicit.

**D. Logical model and target contract**

Add a compact ERD / relationship diagram: Borrower → Financial exposure → Financed emissions (0 or 1 row per loan in this demo), with Lineage and Reporting controls. Use field-group previews and key labels rather than listing every field in the diagram. Show the actual mapped canonical table below or expandable. Include the independently defined target data dictionary with entity, field, type, unit, grain, reporting relevance, transformation, validation and requiredness; link standards references. Make clear which implementation elements are not prescribed disclosure fields. Show original vs canonical schemas side by side on request. Keep the model tab tied to baseline source data, even during reporting simulation.

### Tab 3 — Gap & automation

Lead with a summary of the two gap categories, two unique loans and GBP 300k uncovered exposure, with a bar/chart of target field completeness. Show an interactive field-level mapping matrix (source, target, mapping type, source availability, distinct-loan completeness, rule, action) with entity/action/status filters; highlight Scope 3 10/12 versus S1/S2 11/12. Show the loan gap table with type, impacted exposure, specific missing fields, recommended resolution, responsible role and source lineage. Show the automation opportunity matrix: manual challenge → implemented/proposed solution → status → remaining human/external input. Visually separate deterministic transformations from genuinely missing data or governance review. Avoid invented time savings, confidence percentages or compliance scores. The baseline gap assessment remains unchanged by the Reporting tab simulation.

### Tab 4 — Reporting (one industry, more analytical depth)

No industry selector or cross-industry comparison. The industry is always Manufacturing; use a single sub-sector selector (`All manufacturing`, `Industrial machinery`, `Metals and fabricated products`, `Automotive components`, `Packaging and materials`) and optionally a loan drill-down. Apply the selector exactly once to canonical records before deriving all page metrics, charts, extracts and gaps. Do not build separate source joins or filters in each chart. Label sub-sector splits as internal illustrative breakdowns, not official taxonomies.

At the top, show total gross exposure, covered exposure, exposure coverage, uncovered exposure, number of complete loans / total loans, and total supplied financed emissions (covered loans only). Show the reporting period and units clearly. Present a visible note that numerical completeness does not equal verified data.

Build these four core charts, in a 2x2 desktop grid if practical:

1. **Financial exposure and data coverage by manufacturing sub-sector** — stacked horizontal GBP bars of covered and uncovered exposure; labels or tooltips for totals and percentages. Display the selected sub-sector(s) only. This is the primary bridge between the financial and sustainability views.
2. **Financed emissions by scope and sub-sector** — stacked bar chart for supplied Scope 1, 2, 3 in tCO2e, aggregated from fully covered loans. Include legend, tooltip and note that excluded/partial emissions are not zero. Do not chart GBP and tCO2e on a single misleading axis.
3. **Exposure coverage / gap composition** — donut or horizontal 100% stacked bar for covered, no matched record and partial scope (exposure amounts and shares). Clearly label uncovered exposure and distinguish gap reasons. Do not use loan counts as an exposure denominator.
4. **Loan-level emissions and source provenance** — sortable horizontal bar chart of supplied total emissions for covered loans, showing loan ID, sub-sector and data source in tooltip/adjacent details. Uncovered loans appear in the gap table rather than as zero-emissions bars. Include a separate compact source-mix table or chart for exposure by synthetic borrower disclosure / provider estimate / sector proxy / uncovered, so reported vs estimated inputs are visible. If a single chart library is used, build charts with native interactivity/tooltip; avoid custom click handling unless existing support is straightforward.

Below the charts, show the two reconciled extracts with totals and four sub-sector rows in All view (one row when filtered):
- **Illustrative IFRS 7 exposure extract**: sub-sector, loan count, gross exposure, with optional maturity date detail at loan level; no claims that this is the full standard.
- **Illustrative IFRS S2 financed-emissions extract**: sub-sector, asset class (Corporate loan), gross exposure, covered exposure, coverage %, Scope 1, 2, 3 and complete-case total tCO2e, methodology/evidence caveat. Optional if time: descriptive supplied emissions intensity in tCO2e per GBP million covered exposure, explicitly not WACI or a mandated metric. Guard zero denominator; do not dilute incomplete data with uncovered exposure.

Provide a drill-down with a selected loan and original financial row, original sustainability row and canonical row side by side. Show raw→mapped values, source IDs, original units, gap reason and aggregation contribution. For any sub-sector, display the contributing canonical loan IDs and gross exposures. The user should be able to trace GBP 600k Industrial machinery exposure to FIN-2026-001/002/003 and see the 002 missing record.

Include a labelled **Simulate supplied missing data** control. It is not an AI estimate, production calculation or change in environmental performance. Apply only to a copy of the canonical inputs/session data, never the CSVs. Supply hypothetical record `SIM-2026-002` with 30/10/60 tCO2e and hypothetical Scope 3 = 44 tCO2e for 007 (keep original S1=20 and S2=6; identify the supplied S3 as `SIM-2026-007`). Preserve original evidence and distinguish original vs simulated field provenance. Mark both as illustrative and not externally verified. Show baseline and simulated values, improve coverage to 100%, and provide a reset. Charts, tables and gaps must reflect the selected scenario consistently; source-mix categories identify simulated data separately. Do not treat baseline source gaps as resolved outside the simulated reporting view.

## 4. Acceptance criteria / deterministic outputs

### Baseline canonical result (complete-case convention)

| Manufacturing sub-sector | Loan count | Complete loans | Gross GBP | Covered GBP | Gap GBP | Coverage | S1 t | S2 t | S3 t | Total t |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Industrial machinery | 3 | 2 | 600000 | 400000 | 200000 | 66.7% | 63 | 12 | 132 | 207 |
| Metals and fabricated products | 3 | 3 | 350000 | 350000 | 0 | 100.0% | 68 | 17 | 149 | 234 |
| Automotive components | 3 | 2 | 300000 | 200000 | 100000 | 66.7% | 33 | 10 | 89 | 132 |
| Packaging and materials | 3 | 3 | 250000 | 250000 | 0 | 100.0% | 29 | 7 | 63 | 99 |
| ALL Manufacturing | 12 | 10 | 1500000 | 1200000 | 300000 | 80.0% | 193 | 46 | 433 | 672 |

- 12 financial rows, 11 sustainability rows, 12 canonical rows, 11 matched, 10 complete; loan completeness 83.3%; scope S1/S2 each 11/12, S3 10/12.
- Gap 002 = GBP 200,000, no matched row. Gap 007 = GBP 100,000, missing Scope 3 only. The gap types are mutually exclusive for exposure aggregation: GBP 300k total, not multiplied by missing field count.
- Source-mix covered exposure: GBP 780k synthetic borrower disclosure, GBP 250k provider estimate, GBP 170k sector proxy; GBP 300k uncovered. The chart/summary totals GBP 1.5m.
- 005 and 011 convert exactly to 26/5/55 and 5/1/12 tCO2e respectively. 001's zero counts as supplied. 007's 20/6 must remain visible in canonical/trace views but are excluded from complete-case aggregates.
- Original financial exposure reconciliation: GBP 1.5m before and after standardisation. An inner join would lose GBP 200k.
- Baseline reporting period 2026; no invented multi-period trends or actual verification claims.

### Simulated result (all Manufacturing)

- Gross exposure GBP 1,500,000 unchanged; covered GBP 1,500,000; uncovered GBP 0; coverage 100.0%; complete loans 12/12; zero missing-emissions gaps in the simulated view.
- S1 243.0 tCO2e; S2 62.0; S3 537.0; total 842.0 tCO2e. Industrial machinery total 307 t; Automotive components total 202 t; other sub-sectors unchanged.
- Original CSV bytes and baseline model/gap assessment remain unchanged; reset restores baseline. Higher supplied emissions reflect improved coverage, not higher underlying emissions.

## 5. Build and verify in three stages

### Stage 1 — fixtures, model, pipeline and tests

Implement fixture updates, catalogue/rule changes, validation, canonical builder, completeness profiling, gap reasons, aggregation functions and traceability. Unit-test all baseline and simulated results above, per sub-sector filters, field completeness, 0 vs null, kg→t conversions, partial match, missing match, uniqueness, duplicate source IDs, bad units/codes, non-finite/negative/non-numeric input, invalid keys/context, orphan record, missing columns, empty covered subset and zero denominator. Verify all reports use the same canonical filtered records and chart datasets reconcile to reports. Test simulated field provenance and reset, and unchanged raw fixtures. Run existing regression tests and revise only expectations intentionally superseded by the new default fixture.

### Stage 2 — visual app

Implement all four tabs, especially the Standardised model diagram and actual before/rule/after explorer. Make the Reporting tab graph-led, with correct units, sub-sector filter and no cross-industry view. Verify by running `uv sync --locked`, full test suite and headless app smoke test. Use Streamlit AppTest if compatible or documented manual checks. Render the app at desktop width and check readability, clipped labels and chart legends. Test all four example records, all four sub-sector selections, the baseline vs simulated view, drill-down, chart totals and reset. Test filtered examples: Industrial machinery GBP 600k/400k covered/66.7%/207 t, Automotive components GBP 300k/200k covered/66.7%/132 t. Verify gap/automation and legacy data stay baseline while Reporting is simulated. If time is tight, prioritise working flow and four charts over custom polish or optional metrics.

### Stage 3 — handoff

Update README and presenter guide with exact setup, run and test commands, fixture definitions, diagram explanation, coverage rule, known limitations and expected values. Include a short fallback walkthrough with exact figures. Keep the app and repo simple and reproducible.

Three-minute presentation narrative:
- 0:00–0:30 Legacy: one manufacturing portfolio, two sources, 12 vs 11 rows, mixed units and missing values.
- 0:30–1:25 Standardised model: walk left→right through the target-driven engine, select 005 to demonstrate 26,000 kg → 26 t, then 002 to show why the left join matters and missing values are preserved. Show the canonical model and shared outputs.
- 1:25–1:55 Gaps/automation: show 002 and 007, GBP 300k total, and distinguish automated mapping/unit conversion from external data collection and human review.
- 1:55–2:35 Reporting: show the four graphs, GBP 1.5m exposure, GBP 1.2m covered, 80%, 672 t supplied. Filter Automotive components or Industrial machinery and trace the affected loan.
- 2:35–3:00 Remediation: return to All, supply the hypothetical missing values, show 100% coverage and unchanged GBP 1.5m exposure; reset. Close with “Standardise once, report from one shared model.”

References (context, not certification):
- IFRS 7 Financial Instruments: Disclosures: https://www.ifrs.org/issued-standards/list-of-standards/ifrs-7-financial-instruments-disclosures/
- IFRS S2 Climate-related Disclosures: https://www.ifrs.org/issued-standards/ifrs-sustainability-standards-navigator/ifrs-s2-climate-related-disclosures/
- IFRS S2 GHG disclosure amendments (verify applicable effective dates before any regulatory assertions): https://www.ifrs.org/content/dam/ifrs/publications/amendments/english/2025/issb-2025-1-amendments-ifrs-s2.pdf
- DBS Annual Report 2025 and Sustainability Report 2025 as presentation examples only: https://www.dbs.com/iwov-resources/images/investors/annual-report/dbs-annual-report-2025.pdf ; https://www.dbs.com/iwov-resources/images/sustainability/reporting/pdf/web/DBS_SR2025.pdf

## Final response and checkpoints

After each stage state changed files, commands, passed tests, failures and blockers; continue automatically if checks pass. Stop only if changes would require destructive Git operations or material scope changes. At the end provide implementation summary, exact run/test commands, verified baseline/simulation metrics, test results, and limitations. Do not claim a check passed unless executed. Do not commit or push unless requested.
