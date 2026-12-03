"""The baseline standardisation journey and actual before/after examples."""

from dataclasses import asdict
from decimal import Decimal

import streamlit as st

from reporting_poc.legacy_model import SCOPE_COLUMNS, SourceTable
from reporting_poc.presentation import gbp, tonnes
from reporting_poc.reporting import LoanTrace, ReportingView
from reporting_poc.rules import INDUSTRY_RULE, RULE_LABELS, SUBSECTOR_RULE, UNIT_RULE
from reporting_poc.standard_model import SCOPE_LABELS
from reporting_poc.target_model import ENTITIES, TargetCatalogue

EXAMPLES = {
    "LN-2026-005": "005 · Unit conversion",
    "LN-2026-001": "001 · Zero is valid",
    "LN-2026-002": "002 · Missing record",
    "LN-2026-007": "007 · Partial record",
}

FLOW = """
<style>
.compass-flow {display:grid;grid-template-columns:minmax(0,1fr) auto minmax(0,1.2fr) auto minmax(0,1fr);
align-items:center;gap:.55rem;margin:1rem 0;color:inherit}
.compass-node {border:1px solid #62819d77;border-radius:.65rem;padding:.9rem .9rem .75rem;
background:#7bafe510;overflow-wrap:anywhere}
.compass-node.engine {border-color:#b2671d88;background:#d28d4712}
.compass-node.model {border-color:#098a7d88;background:#0e988a14}
.compass-node p {margin:.45rem 0;font-size:.9rem}
.compass-node strong {display:block;margin-bottom:.4rem}
.compass-arrow {font-size:1.45rem;text-align:center}
@media(max-width:720px) {
  .compass-flow {grid-template-columns:minmax(0,1fr)}
  .compass-arrow {transform:rotate(90deg);line-height:1}
}
</style>
<div class="compass-flow" role="group" aria-label="Sources to standardisation engine to canonical model">
  <div class="compass-node">
    <strong>Legacy sources</strong>
    <p>Financial CSV · loan IDs, codes and GBP</p>
    <p>Sustainability CSV · scopes, mixed units and blanks</p>
  </div>
  <div class="compass-arrow" aria-label="feeds">→</div>
  <div class="compass-node engine">
    <strong>Standardisation engine</strong>
    <p><b>Independent target catalogue ↓</b></p>
    <p>Map fields and meaning<br>Normalise codes and units<br>Match by loan ID<br>Validate and surface gaps</p>
  </div>
  <div class="compass-arrow" aria-label="produces">→</div>
  <div class="compass-node model">
    <strong>Canonical loan records</strong>
    <p>Borrower, exposure, emissions, lineage and controls</p>
    <p><b>↓ IFRS 7 extract · IFRS S2 extract · gap assessment</b></p>
  </div>
</div>
"""


def canonical_row(trace: LoanTrace) -> dict:
    loan = trace.canonical
    row = asdict(loan)
    row.pop("financed_emissions")
    row.pop("simulated_scopes")
    row.pop("scenario_record_id")
    row.update(asdict(loan.financed_emissions))
    row.update(
        matched_emissions_record=loan.matched_emissions_record,
        is_emissions_covered=loan.is_emissions_covered,
        gap_reason=loan.gap_reason,
        data_needed=loan.data_needed,
    )
    return row


def _raw_scopes(trace: LoanTrace) -> str:
    row = trace.original_emissions_row
    if row is None:
        return "No matching sustainability row"
    parts = [f"{Decimal(row[column]):,f}" if row[column].strip() != "" else "Missing" for column in SCOPE_COLUMNS]
    return f"{' / '.join(parts)} {row['emissions_unit']}"


def _explore(view: ReportingView) -> None:
    st.subheader("Before → rule → after")
    by_id = {trace.canonical.loan_id: trace for trace in view.traces}
    choices = tuple(loan_id for loan_id in EXAMPLES if loan_id in by_id)
    if not choices:
        st.info("The fixture provides no matching explorer examples.")
        return
    selected = st.selectbox("Transformation example", choices, format_func=EXAMPLES.__getitem__, key="model_example")
    trace = by_id[selected]
    loan = trace.canonical
    before, rule, after = st.columns(3, gap="medium")
    with before.container(border=True):
        st.markdown("**Before · legacy values**")
        financial = trace.financial_row
        st.write(f"**{financial['legacy_industry_code']} / {financial['legacy_subsector_code']}**")
        st.write(f"Gross exposure **{gbp(loan.gross_exposure_gbp)}**")
        st.write(f"Scopes 1 / 2 / 3 · **{_raw_scopes(trace)}**")
        st.caption(f"{loan.financial_source_file} · {loan.financial_source_record_id}")
        if loan.matched_emissions_record:
            st.caption(f"{loan.emissions_source_file} · {loan.emissions_source_record_id}")
        else:
            st.warning("Missing · the match ends at the financial row.")
        with st.expander("Full original records"):
            st.dataframe([financial], hide_index=True)
            if trace.original_emissions_row is not None:
                st.dataframe([trace.original_emissions_row], hide_index=True)
    with rule.container(border=True):
        st.markdown("**Rule · standardise and validate**")
        st.write(f"**Transform** · {RULE_LABELS[INDUSTRY_RULE]}.")
        st.write(f"**Transform** · {RULE_LABELS[SUBSECTOR_RULE]}.")
        st.write(f"**Transform** · {RULE_LABELS[UNIT_RULE]}")
        st.write("**Reuse** · Preserve GBP exposure. **Derive** · Check all three scopes.")
        if loan.matched_emissions_record:
            st.caption("Review · Evidence and methodology require sign-off.")
    with after.container(border=True):
        st.markdown("**After · canonical values**")
        st.write(f"**{loan.industry} / {loan.manufacturing_subsector}**")
        st.write(f"Gross exposure **{gbp(loan.gross_exposure_gbp)}**")
        scopes = " / ".join(map(tonnes, loan.financed_emissions.scopes))
        st.write(f"Scopes 1 / 2 / 3 · **{scopes} tCO₂e**")
        if loan.is_emissions_covered:
            st.success(f"Covered · {tonnes(loan.financed_emissions.total_tco2e)} tCO₂e")
        elif loan.matched_emissions_record:
            st.warning(f"{loan.gap_reason}. Known scopes are retained and excluded from complete-case totals.")
        else:
            st.warning("No matched record. All scopes remain missing and exposure is retained.")
    st.caption("Code translation and unit conversion change how values are represented. Exposure and physical emissions keep their original meaning.")


def render_standardised(
    catalogue: TargetCatalogue, financial: SourceTable, emissions: SourceTable, view: ReportingView
) -> None:
    st.header("From legacy records to canonical data")
    st.caption("The independent catalogue defines the target. The pipeline applies that contract to produce populated canonical records.")
    st.html(FLOW)
    sources, canonical, complete, exposure = st.columns(4)
    sources.metric("Financial / sustainability rows", f"{len(financial.rows)} / {len(emissions.rows)}")
    canonical.metric("Canonical loans", view.total.loan_count)
    complete.metric("Complete / gaps", f"{view.total.complete_loan_count} / {len(view.gaps)}")
    exposure.metric("Gross exposure retained", gbp(view.total.gross_exposure_gbp))
    _explore(view)

    st.subheader("Join and reconcile to the financial source")
    matched = [trace.canonical for trace in view.traces if trace.canonical.matched_emissions_record]
    matched_exposure = sum((loan.gross_exposure_gbp for loan in matched), Decimal(0))
    left, inner = st.columns(2)
    with left.container(border=True):
        st.markdown("**Left join · used by both extracts**")
        st.write(f"{len(financial.rows)} financial → {len(matched)} matched + "
                 f"{len(financial.rows) - len(matched)} unmatched → {view.total.loan_count} canonical loans")
        st.write(f"**{gbp(view.total.gross_exposure_gbp)}** retained")
    with inner.container(border=True):
        st.markdown("**Inner join · comparison**")
        st.write(f"{len(matched)} loans and **{gbp(matched_exposure)}** would remain.")
        st.write(f"{gbp(view.total.gross_exposure_gbp - matched_exposure)} would be hidden. Partial rows still match.")
    st.write(f"**{view.total.complete_loan_count} complete + {len(matched) - view.total.complete_loan_count} partial** "
             f"among matched loans · **{gbp(view.total.covered_exposure_gbp)} covered** · "
             f"**{gbp(view.total.uncovered_exposure_gbp)} uncovered**")

    st.subheader("Logical model and target contract")
    st.markdown("**Borrower** (borrower ID) → **Financial exposure** (loan ID) → **Financed emissions** (zero or one source row per loan)")
    st.caption("Source lineage links records back to the originals. Reporting controls describe completeness, gaps and derived totals.")
    with st.expander("Canonical records and original schemas"):
        rows = [canonical_row(trace) for trace in view.traces]
        st.dataframe(rows, hide_index=True)
        sources, mapped = st.columns(2)
        sources.dataframe([{"Financial": name} for name in financial.columns], hide_index=True)
        sources.dataframe([{"Sustainability": name} for name in emissions.columns], hide_index=True)
        if rows:
            mapped.dataframe([{"Canonical": name} for name in rows[0]], hide_index=True)
    with st.expander(f"Target dictionary · {len(catalogue.fields)} elements · v{catalogue.version}"):
        entity = st.selectbox("Target entity", ("All entities", *ENTITIES), key="target_entity")
        st.dataframe(
            [{
                "Entity": field.entity, "Target field": field.field, "Definition": field.definition,
                "Data type": field.data_type, "Unit": field.unit, "Grain": field.grain,
                "Reporting relevance": field.reporting_relevance, "Rule": field.rule_description,
                "Validation": field.validation, "Required": field.required_for_demo,
            } for field in catalogue.fields if entity in ("All entities", field.entity)],
            hide_index=True,
        )
        st.markdown(" · ".join(f"[{name}]({catalogue.references[name]})" for name in ("IFRS 7", "IFRS S2")))
        st.caption("Regulatory references provide context. Keys, source units and lineage are technical implementation fields.")
