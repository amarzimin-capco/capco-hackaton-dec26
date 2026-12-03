# Codex task: ISSB Compass — standards-aligned data model and gap-analysis accelerator

## Goal

Develop a time-boxed proof of concept that uses synthetic data to visualise an ideal, standards-aligned reporting model, compare it against legacy data structures, and identify gaps and automation opportunities. The interactive reporting extracts are downstream evidence that the model works, not the primary deliverable.

Use the two supplied CSVs and the independently defined `target_reporting_model.json` (24 selected implementation elements). Treat the HTML `meridian_reporting_demo.html` as a tested visual and behavioural reference, not production code. Keep the existing Python scaffold on `dev`; implement a one-page Streamlit app with four tabs: Legacy data, Ideal data model, Gap & automation, Reporting.

The demo must produce an **Illustrative IFRS 7 exposure extract** and an **Illustrative IFRS S2 financed-emissions extract** from a shared canonical loan model. This is not a compliance assessment or an official IFRS database schema. It validates, maps and aggregates supplied pre-calculated financed-emissions inputs; it does not calculate financed emissions from borrower emissions. Distinguish reporting requirements from internal technical keys and controls. The coverage metric is a complete-case prototype metric, not a regulatory compliance score.

## Repository guardrails

- Use the existing Python scaffold on the `dev` branch.
- First inspect `git status`, the current branch, `pyproject.toml`, the package layout and existing tests.
- Do not reinitialise the repository, discard unrelated changes, rewrite working components or use destructive Git commands.
- Follow the existing project conventions where they exist.
- Use `uv` as the dependency and execution tool. Add Streamlit through `uv` and update the lockfile.
- Keep business logic outside the Streamlit view so it can be unit tested.
- Use `Decimal` or integer pence for money internally; do not use binary floats for GBP amounts.

## Fixed demo data

Create these exact files under the repository's data directory, unless the supplied files already exist with the same content:

- `ifrs_legacy_financials.csv`
- `issb_legacy_sustainability.csv`

### Financial source

The financial source contains three 2026 corporate loans for fictional **Meridian Bank UK**:

| loan_id | legacy industry | gross exposure |
|---|---|---:|
| LN-2026-001 | MFG | GBP 100,000 |
| LN-2026-002 | MFG | GBP 200,000 |
| LN-2026-003 | RTL | GBP 300,000 |

Use the source record IDs and other metadata from the supplied CSV. Map:

- `MFG` -> `Manufacturing`
- `RTL` -> `Retail`

These are synthetic legacy-to-display mappings, not a production regulatory taxonomy. Do not describe them as GICS classifications. State that a production implementation would require an approved industry-classification mapping and governance.

### Sustainability source

The sustainability source contains complete, pre-calculated financed-emissions records for:

- `LN-2026-001`: Scope 1 = 18.0, Scope 2 = 0.0, Scope 3 = 42.0 tCO2e
- `LN-2026-003`: Scope 1 = 6.0, Scope 2 = 4.0, Scope 3 = 30.0 tCO2e

There is intentionally **no emissions row** for `LN-2026-002`.

A numeric zero is supplied data. Do not use truthiness, a positive-value check or an emissions-total check to determine coverage. A loan is covered only when an emissions source row exists and all three required scope fields are non-null and numeric. Thus `0.0` is valid, while blank/null is missing.

## Canonical loan model

Join the sources with a left join from financial loans to emissions on `loan_id`. Preserve, with unambiguous names:

- `loan_id`
- `borrower_id`
- `borrower_name`
- readable `industry`
- `asset_class`
- `gross_exposure_gbp`
- all three financed-emissions scope values
- `is_emissions_covered`
- `gap_reason`
- `data_needed`
- `financial_source_file`
- `financial_source_record_id`
- `emissions_source_file`
- `emissions_source_record_id`
- emissions source, verification status and calculation-method metadata

For the missing emissions row, retain the GBP 200,000 exposure and populate:

- `is_emissions_covered = false`
- `gap_reason = "No financed-emissions record matched to loan_id"`
- `data_needed = "Scope 1, Scope 2 and Scope 3 financed emissions in tCO2e, source, verification status and calculation method"`

Do not invent emissions and do not convert missing values to zero.

## Validation requirements

Fail before producing reports when any of these conditions occur:

- duplicate `loan_id` values in either source;
- duplicate source record IDs within a source;
- missing required columns;
- blank key IDs;
- unknown legacy industry codes;
- non-numeric or negative exposure values;
- non-numeric or negative supplied emissions values; or
- emissions records whose `loan_id` does not exist in the financial source.

Raise a clear domain-specific validation error that names the source, field and offending value or IDs. The Streamlit app must display the error clearly and stop report rendering rather than showing partial or misleading totals.

## Stage 1: target model, comparison and reporting pipeline

Keep the target model independent of observed source columns. Use `target_reporting_model.json` as the initial requirements catalogue; validate its entries and explicitly map them to the CSVs. Do not infer the ideal model merely by joining existing columns. Preserve target fields and definitions, grain, units, validation rules, references and mapping type. Implement a canonical logical view with borrower, exposure, emissions, lineage and derived reporting controls. The application may use flat data structures for speed.

Generate a source-to-target assessment programmatically. For every target element, report structural source availability separately from loan-level completeness. Classify mapping action as Reuse, Transform, Derive, Review or Missing. A field may be transformable yet incomplete; do not conflate the two. Count coverage against distinct financial loan IDs, not source row counts; check duplicate IDs before joining. Include verification/methodology review even if scope values are supplied. Baseline target catalogue has 24 elements: 8 reuse, 9 transform, 5 derive and 2 review; all mapped source columns exist, but 9 emissions-related source fields have values for only 2 of 3 loans. Those are nine affected fields arising from one missing loan record, not nine separate loan gaps.

Generate an automation opportunity matrix with process, current manual challenge, proposed automated approach, implementation status and any human or external dependency. Distinguish implemented from future opportunities. Prioritise deterministic mapping, integration, validation, reconciliation, gap detection, aggregation and lineage. New emissions data collection remains external; method and evidence require human review.


Implement pure, testable functions for at least:

- loading each source;
- validating keys and required fields;
- mapping industry codes;
- creating the canonical loan model;
- applying an optional industry filter once;
- building the IFRS 7-inspired exposure summary;
- building the IFRS S2-inspired financed-emissions summary;
- building the data-gap table; and
- producing trace records from summary rows back to the original source rows and canonical rows.

Both report summaries and the gap table must be derived from the same filtered canonical records. Do not independently join or filter data for each report.

### Exposure summary

For each selected industry, show:

- industry;
- loan count; and
- gross exposure in GBP.

### Financed-emissions summary

For each selected industry, show:

- total exposure;
- covered exposure;
- coverage percentage;
- Scope 1 financed emissions;
- Scope 2 financed emissions;
- Scope 3 financed emissions; and
- total financed emissions.

Aggregate emissions only from covered rows. Keep missing-emissions loans in total exposure and outside covered exposure.

### Required deterministic results

Overall:

- Manufacturing exposure: GBP 300,000
- Retail exposure: GBP 300,000
- Portfolio exposure: GBP 600,000
- Covered exposure: GBP 400,000
- Coverage: 66.7% when displayed to one decimal place
- Scope 1 emissions: 24.0 tCO2e
- Scope 2 emissions: 4.0 tCO2e
- Scope 3 emissions: 72.0 tCO2e
- Total emissions: 100.0 tCO2e
- One gap: `LN-2026-002`, GBP 200,000

Manufacturing filter:

- total exposure: GBP 300,000
- covered exposure: GBP 100,000
- coverage: 33.3%
- total emissions: 60.0 tCO2e
- one gap: `LN-2026-002`, GBP 200,000
- the GBP 300,000 exposure must trace to `FIN-2026-001` and `FIN-2026-002`

Retail filter:

- total exposure: GBP 300,000
- covered exposure: GBP 300,000
- coverage: 100.0%
- total emissions: 40.0 tCO2e
- no gap

### Stage 1 tests

Add tests that prove:

- all deterministic results above;
- the Scope 2 value of `0.0` for `LN-2026-001` is treated as supplied data;
- an absent emissions row creates a gap but leaves exposure totals unchanged;
- a blank scope value makes a matched emissions row incomplete and uncovered;
- duplicate loan IDs in either source fail fast with a clear message;
- duplicate source record IDs fail fast;
- unknown industry codes fail fast;
- an orphan emissions loan ID fails fast; and
- both reports consume the same canonical records after filtering.

Also test the independent model and field comparison (24 elements, 9 affected source fields, zero counts as populated), structural vs record-level gaps, and explicit implemented vs proposed automation status. Test that a simulated complete record (30/10/60 tCO2e with ID `SIM-2026-002`) can be applied to a copy of canonical inputs without modifying source files or baseline assessments; reset restores original data. Portfolio exposure stays GBP 600,000; covered exposure becomes GBP 600,000; coverage 100%; supplied emissions total 200.0 tCO2e; no missing-record gaps. Manufacturing becomes GBP 300,000 covered, 100% coverage and 160.0 tCO2e. The hypothetical record must not be represented as original or verified evidence.

Run the repository's full test suite. Do not proceed to Stage 2 until Stage 1 passes.

## Stage 2: one-page Streamlit demo with four tabs

Add Streamlit through `uv` and update the lockfile. Use a single page; show a concise current-state → independent target model → gap and automation → reporting transformation journey. Use the supplied HTML as the visual target. The app must open on Legacy data, not a dashboard of emissions KPIs. Keep the visible disclaimer: Synthetic data; illustrative extracts only; not a compliance assessment.

1. **Legacy data:** inspect both original CSVs, counts, columns and data profiles. Show three financial loans, two emissions records, legacy industry codes, and the GBP 200,000 exposure without emissions. Original inputs remain unchanged in all scenarios.
2. **Ideal data model:** visualise borrower, financial exposure, financed emissions, source lineage and reporting controls, with key relationships and two downstream illustrative extracts. Render the independent target catalogue with entity, field, definition, data type, units, grain, validation and reporting relevance. Add an entity filter and links to the standards. Explain that this is a proposed technical model.
3. **Gap & automation:** render source-to-target mapping for every catalogue element. Include source, target, mapping action, structural availability, distinct loan-level completeness, transformation and recommended action. Add a filter for mapping actions and missing records. Show the one missing-emissions loan and affected GBP 200,000, plus evidence/methodology review. Render the automation opportunity matrix with implementation status and manual/external dependencies. Keep this assessment tied to original baseline CSVs even when the Reporting tab is simulating remediation.
4. **Reporting:** apply a single industry filter (All, Manufacturing, Retail) to canonical loans, then derive both reports, KPIs and gap table. Retain loan-level traceability with original financial, original emissions and mapped canonical rows side by side. Include a filtered canonical rows table showing source IDs and exposure contributions so the GBP 300,000 Manufacturing total traces to FIN-2026-001 and FIN-2026-002. Keep the missing GBP 200,000 exposure in all financial totals. Add a clearly labelled simulation toggle that supplies hypothetical `SIM-2026-002` (30/10/60 tCO2e) to a copy, and a reset. Never modify original CSVs; original emissions source remains absent, while the canonical row identifies the hypothetical origin. A higher total reflects more covered data, not a change in environmental performance.

Use GBP formatting, one decimal place for percentages and emissions, and label tCO2e units. Avoid new data sources, external APIs, complex AI, authentication or additional reporting lenses.

### Stage 2 checks

Run `uv sync --locked`, the full tests, and a headless Streamlit launch smoke test. Verify all four tabs, target model and mapping filters, baseline KPIs and gap, all three industry filters, traceability, simulation and reset. Verify Manufacturing total GBP 300,000, covered GBP 100,000, 33.3% coverage and GBP 200,000 gap, with both financial source IDs shown. Verify the original CSVs and baseline comparison do not change in the simulated scenario. Prefer Streamlit AppTest when compatible; otherwise document exact manual checks. Do not proceed until these checks pass.

## Stage 3: presentation handoff

Update `README.md` with:

- prerequisites;
- exact setup command;
- exact test command;
- exact launch command;
- data-file locations;
- the fixed expected figures;
- the coverage definition;
- validation behaviour; and
- the prototype's explicit non-goals.

Add `PRESENTER_GUIDE.md` with a three-minute walkthrough:

1. **0:00–0:35 — current state:** three financial records vs two sustainability records; MFG/RTL are legacy codes.
2. **0:35–1:05 — ideal state:** visualise the independent target model, 24 elements and shared canonical view.
3. **1:05–1:45 — gap and automation:** show field-level comparison, filter missing records, distinguish the nine affected fields from one GBP 200,000 loan gap; show automated vs human/external actions.
4. **1:45–2:30 — reporting outcome:** demonstrate the baseline (GBP 600,000 exposure, GBP 400,000 covered, 66.7%, 100.0 tCO2e); filter Manufacturing and trace both source IDs and missing emissions.
5. **2:30–3:00 — remediation:** return to All and simulate the missing record; 100% data coverage, unchanged exposure, 200.0 tCO2e supplied values; reset. Explain this is hypothetical new information, not a compliance certification.

Clearly state:

Automated by the prototype:

- schema validation;
- duplicate/key validation;
- industry-code translation;
- source joining;
- aggregation;
- coverage calculation;
- gap detection; and
- source-to-report traceability.

Still supplied or governed outside the prototype:

- the financed-emissions calculations themselves;
- calculation methodology approval;
- emissions evidence and verification;
- complete industry and asset-class taxonomy;
- regulatory interpretation; and
- sign-off on published disclosures.

Include a fallback walkthrough using the same deterministic figures in case the live app is unavailable.

## Reference links

Include these links in the README and presenter's guide as context. State that they are references and examples only, not proof that the prototype is compliant.

- IFRS 7 Financial Instruments: Disclosures:
  https://www.ifrs.org/issued-standards/list-of-standards/ifrs-7-financial-instruments-disclosures/

- IFRS S2 Climate-related Disclosures:
  https://www.ifrs.org/issued-standards/ifrs-sustainability-standards-navigator/ifrs-s2-climate-related-disclosures/

- December 2025 IFRS S2 greenhouse-gas disclosure amendments, including commercial-banking financed-emissions requirements:
  https://www.ifrs.org/content/dam/ifrs/publications/amendments/english/2025/issb-2025-1-amendments-ifrs-s2.pdf

- DBS Annual Report 2025, as an example of bank financial-risk/exposure reporting:
  https://www.dbs.com/iwov-resources/images/investors/annual-report/dbs-annual-report-2025.pdf

- DBS Sustainability Report 2025, especially the portfolio-alignment, data-coverage and IFRS S2 cross-reference sections, as an example of sustainability-reporting presentation:
  https://www.dbs.com/iwov-resources/images/sustainability/reporting/pdf/web/DBS_SR2025.pdf

Do not copy DBS branding, layouts or data, and do not imply DBS endorsement.

## Final verification and response

At the end of each stage, report:

- files changed;
- commands run;
- tests/checks passed;
- any issue found; and
- whether it changes the agreed scope.

Continue automatically when a stage passes. Stop and report only when a failure cannot be fixed without changing scope or discarding user work.

In the final response, provide:

- a concise implementation summary;
- exact commands to run;
- test results;
- the final expected figures;
- known limitations; and
- any remaining blocker.
