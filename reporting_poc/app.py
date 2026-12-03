"""ISSB Compass Streamlit entry point."""

from decimal import Decimal

import streamlit as st

from reporting_poc.assessment import AUTOMATION_OPPORTUNITIES, FieldAssessment, assess_target
from reporting_poc.charts import completeness_chart, exposure_chart, gap_chart, loan_chart, scope_chart
from reporting_poc.gap_analysis import EmissionsGap
from reporting_poc.legacy_model import SCOPE_COLUMNS, SourceTable
from reporting_poc.mapping import map_loans
from reporting_poc.model_view import canonical_row, render_standardised
from reporting_poc.presentation import gbp, percent, tonnes
from reporting_poc.reporting import ReportingView, build_reporting_view, emissions_extract, exposure_extract
from reporting_poc.rules import SUBSECTORS
from reporting_poc.standard_model import ReportingLoan, SCOPE_LABELS
from reporting_poc.synthetic_data import load_demo_data
from reporting_poc.target_model import ENTITIES, MAPPING_ACTIONS, load_target_catalogue
from reporting_poc.validation import SourceValidationError

TABS = ("Legacy data", "Standardised model", "Gap & automation", "Reporting")
ALL = "All manufacturing"


def _source_profile(source: SourceTable) -> list[dict]:
    return [
        {
            "Source column": column,
            "Populated records": sum(row[column].strip() != "" for row in source.rows),
            "Total records": len(source.rows),
        }
        for column in source.columns
    ]


def _legacy(financial: SourceTable, emissions: SourceTable, view: ReportingView) -> None:
    st.header("Two source files describe one loan portfolio")
    st.caption("The financial extract anchors exposure. The sustainability extract contributes supplied financed emissions where a record matches.")
    left, right = st.columns(2)
    with left.container(border=True):
        st.subheader("Financial source")
        st.caption(financial.filename)
        st.metric("Financial loans", len(financial.rows), help="One row per funded corporate loan.")
        st.write(f"**{gbp(view.total.gross_exposure_gbp)}** gross exposure · "
                 f"Legacy sub-sector codes {', '.join(sorted({row['legacy_subsector_code'] for row in financial.rows}))}")
        st.dataframe(
            [{"Loan ID": row["loan_id"], "Legacy sub-sector": row["legacy_subsector_code"],
              "gross_exposure_gbp": gbp(Decimal(row["gross_exposure_gbp"]))} for row in financial.rows[:3]],
            hide_index=True,
        )
        with st.expander("Financial records and column profile"):
            st.dataframe(financial.rows, hide_index=True)
            st.dataframe(_source_profile(financial), hide_index=True)
    with right.container(border=True):
        st.subheader("Sustainability source")
        st.caption(emissions.filename)
        st.metric("Sustainability rows", len(emissions.rows), help="Supplied inputs with a raw unit per row.")
        st.write(f"**{view.total.complete_loan_count}** complete · Units "
                 f"{', '.join(sorted({row['emissions_unit'] for row in emissions.rows}))}")
        preview = [row for row in emissions.rows if row["loan_id"][-3:] in ("001", "005", "007")]
        st.dataframe(
            [{"Loan ID": row["loan_id"], "Raw unit": row["emissions_unit"],
              **{label: row[column] if row[column].strip() != "" else "Missing"
                 for label, column in zip(SCOPE_LABELS, SCOPE_COLUMNS, strict=True)}}
             for row in preview],
            hide_index=True,
        )
        with st.expander("Sustainability records and column profile"):
            st.dataframe(emissions.rows, hide_index=True)
            st.dataframe(_source_profile(emissions), hide_index=True)
    if view.gaps:
        st.subheader("Gaps carried into the shared model")
        _gap_table(view.gaps)
    st.caption("A shared model applies the same matching, conversion and completeness rules to both reporting extracts.")


def _gap_table(gaps: tuple[EmissionsGap, ...]) -> None:
    if not gaps:
        st.success("All selected loans have three supplied scopes in this scenario.")
        return
    st.dataframe(
        [
            {
                "Loan ID": gap.loan_id, "Borrower": gap.borrower_name, "Sub-sector": gap.manufacturing_subsector,
                "Gap type": gap.gap_type, "Affected exposure": gbp(gap.affected_exposure_gbp),
                "Missing fields": ", ".join(gap.missing_scopes), "Action": gap.data_needed,
                "Responsible role": gap.responsible_role, "Financial source ID": gap.financial_source_record_id,
                "Emissions source ID": gap.emissions_source_record_id or "No match",
            }
            for gap in gaps
        ],
        hide_index=True,
    )


def _assessment_status(row: FieldAssessment) -> str:
    if row.computable is not None:
        return "Computable" if row.computable else "Unavailable"
    if row.column_present is None:
        return "Derived control"
    if not row.column_present:
        return "Missing column"
    return "Incomplete values" if row.missing_loan_ids else "Complete values"


def _gap_and_automation(rows: tuple[FieldAssessment, ...], view: ReportingView) -> None:
    st.header("Where the source data falls short")
    gaps, exposure, matched, complete = st.columns(4)
    gaps.metric("Loans with gaps", len(view.gaps))
    exposure.metric("Uncovered exposure", gbp(view.total.uncovered_exposure_gbp))
    matched_count = sum(trace.canonical.matched_emissions_record for trace in view.traces)
    matched.metric("Matched records", f"{matched_count}/{view.total.loan_count}")
    complete.metric("Three scopes supplied", f"{view.total.complete_loan_count}/{view.total.loan_count}")
    complete_share = (Decimal(100) * view.total.complete_loan_count / view.total.loan_count
                      if view.total.loan_count else None)
    st.caption(f"Baseline complete-loan share {percent(complete_share)}. Evidence and methodology require separate review.")
    fields = {row.target.field: row for row in rows}
    completeness = [
        {
            "Field": label,
            "Populated loans": fields[f"scope_{index}_tco2e"].populated_loan_count,
            "Total loans": fields[f"scope_{index}_tco2e"].total_loan_count,
        }
        for index, label in enumerate(SCOPE_LABELS, start=1)
        if f"scope_{index}_tco2e" in fields and fields[f"scope_{index}_tco2e"].populated_loan_count is not None
    ]
    st.vega_lite_chart(spec=completeness_chart(completeness), width="stretch")
    _gap_table(view.gaps)
    st.subheader("Field mapping and completeness")
    entity_filter, action_filter, status_filter = st.columns(3)
    entity = entity_filter.selectbox("Entity", ("All entities", *ENTITIES), key="assessment_entity")
    action = action_filter.selectbox("Mapping action", ("All actions", *MAPPING_ACTIONS), key="mapping_action")
    status = status_filter.selectbox(
        "Availability and completeness",
        ("All statuses", "Incomplete values", "Complete values", "Missing column", "Computable", "Unavailable", "Derived control"),
        key="mapping_status",
    )
    shown = []
    for row in rows:
        field = row.target
        availability = _assessment_status(row)
        if entity not in ("All entities", field.entity) or action not in ("All actions", row.action):
            continue
        if status not in ("All statuses", availability):
            continue
        shown.append({
            "Entity": field.entity, "Source": field.source_file, "Source field": field.source_field,
            "Target field": field.field, "Target type / unit": f"{field.data_type} / {field.unit}",
            "Mapping action": row.action,
            "Structural availability": "Derived" if row.column_present is None else ("Present" if row.column_present else "Missing"),
            "Loans with a value": f"{row.populated_loan_count}/{row.total_loan_count}" if row.populated_loan_count is not None else "N/A",
            "Status": availability, "Rule": field.rule_description, "Validation": field.validation,
            "Recommended action": row.recommendation,
        })
    if shown:
        st.dataframe(shown, hide_index=True)
    else:
        st.info("No fields match these filters.")

    st.subheader("Automation and remaining decisions")
    st.dataframe(
        [
            {
                "Process": item.process, "Current manual work": item.manual_challenge,
                "Automated approach": item.approach, "Status": item.status, "Human or external dependency": item.dependency,
            }
            for item in AUTOMATION_OPPORTUNITIES
        ],
        hide_index=True,
    )
    st.caption("Data owners supply missing emissions. Reporting owners review verification and methodology and approve the production taxonomy.")


def _reset_simulation() -> None:
    st.session_state.simulate_remediation = False


def _trace_fields(values: dict) -> None:
    st.dataframe(
        [{"Field": key, "Value": str(value) if value not in (None, "") else "Missing"}
         for key, value in values.items()],
        hide_index=True,
    )


def _trace(view: ReportingView) -> None:
    st.subheader("Trace the selected exposure to source")
    if not view.traces:
        st.info("No loans in this view.")
        return
    st.dataframe(
        [{
            "Loan ID": loan.loan_id, "Sub-sector": loan.manufacturing_subsector,
            "Gross exposure contribution": gbp(loan.gross_exposure_gbp),
            "Financial source ID": loan.financial_source_record_id,
            "Original emissions ID": loan.emissions_source_record_id or "No match",
            "Hypothetical record ID": loan.scenario_record_id or "",
            "Coverage": loan.coverage_state,
        } for loan in (trace.canonical for trace in view.traces)],
        hide_index=True,
    )
    by_id = {trace.canonical.loan_id: trace for trace in view.traces}
    default = next((index for index, item in enumerate(view.traces) if item.canonical.gap_reason), 0)
    if st.session_state.get("trace_loan") not in by_id:
        st.session_state.trace_loan = tuple(by_id)[default]
    selected = st.selectbox("Loan to trace", tuple(by_id), key="trace_loan")
    trace = by_id[selected]
    loan = trace.canonical
    left, middle, right = st.columns(3)
    with left.container(border=True):
        st.markdown("**Original financial record**")
        _trace_fields(trace.financial_row)
    with middle.container(border=True):
        st.markdown("**Original sustainability record**")
        if trace.original_emissions_row is None:
            st.info("No matching original emissions record.")
        else:
            _trace_fields(trace.original_emissions_row)
    with right.container(border=True):
        st.markdown("**Canonical reporting record**")
        scopes = {}
        for label, value in zip(SCOPE_LABELS, loan.financed_emissions.scopes, strict=True):
            scopes[f"{label} (tCO₂e)"] = tonnes(value)
            scopes[f"{label} origin"] = loan.scope_origin(label, value)
        _trace_fields({
            "Loan ID": loan.loan_id, "Sub-sector": loan.manufacturing_subsector,
            "Gross exposure": gbp(loan.gross_exposure_gbp), "Maturity date": loan.maturity_date,
            "Financial source ID": loan.financial_source_record_id,
            "Original emissions ID": loan.emissions_source_record_id,
            "Original emissions unit": loan.source_emissions_unit, **scopes,
            "Coverage": loan.coverage_state,
            "Emissions contribution (tCO₂e)": tonnes(loan.financed_emissions.total_tco2e) if loan.is_emissions_covered else "Excluded",
            "Gap reason": loan.gap_reason or "None",
            "Original emissions source": loan.emissions_source, "Original verification": loan.verification_status,
            "Original calculation method": loan.calculation_method,
            **({"Simulation": f"{loan.scenario_record_id} · illustrative, unverified"} if loan.scenario_record_id else {}),
        })
    with st.expander("All canonical loan fields"):
        st.dataframe([canonical_row(trace)], hide_index=True)


def _charts(view: ReportingView) -> None:
    left, right = st.columns(2)
    with left:
        st.vega_lite_chart(spec=exposure_chart(view), width="stretch")
    with right:
        if view.total.complete_loan_count:
            st.vega_lite_chart(spec=scope_chart(view), width="stretch")
        else:
            st.info("Supplied emissions by scope are unavailable. This selection has no covered loans.")
        st.caption("Only complete loans contribute scope values. Partial and missing inputs stay out of emissions totals.")
    left, right = st.columns(2)
    with left:
        if view.total.gross_exposure_gbp:
            st.vega_lite_chart(spec=gap_chart(view), width="stretch")
        else:
            st.info("Exposure shares are unavailable because gross exposure is zero.")
        st.dataframe(
            [{"Exposure status": status, "Gross exposure": gbp(amount)} for status, amount in view.exposure_by_status.items()],
            hide_index=True,
        )
        st.markdown("**Exposure by synthetic data source**")
        st.dataframe(
            [{"Source": source, "Gross exposure": gbp(amount)} for source, amount in view.source_mix.items()],
            hide_index=True,
        )
    with right:
        sort = st.selectbox("Sort covered loans", ("Highest emissions first", "Loan ID"), key="loan_sort")
        if view.total.complete_loan_count:
            st.vega_lite_chart(spec=loan_chart(view, sort == "Highest emissions first"), width="stretch")
        else:
            st.info("Loan-level emissions are unavailable. Review the gap table for this selection.")


def _reporting(financial: SourceTable, emissions: SourceTable, loans: tuple[ReportingLoan, ...]) -> None:
    st.header("Manufacturing exposure and financed emissions")
    st.caption("At 30 November 2026 · GBP and tCO₂e · Internal illustrative sub-sector breakdown")
    selection = st.selectbox("Manufacturing sub-sector", (ALL, *SUBSECTORS.values()), key="report_subsector")
    scenario, reset = st.columns([3, 1])
    simulate = scenario.toggle("Simulate supplied missing data", key="simulate_remediation")
    reset.button("Reset to baseline", on_click=_reset_simulation, disabled=not simulate, key="reset_simulation")
    view = build_reporting_view(loans, financial, emissions, None if selection == ALL else selection, simulate=simulate)

    if simulate:
        st.warning(
            "Hypothetical and unverified · SIM-2026-002 supplies 30 / 10 / 60 tCO₂e. "
            "SIM-2026-007 supplies 44 tCO₂e for Scope 3. Higher totals reflect added data."
        )
        st.caption(
            f"Baseline → simulated · coverage {percent(view.baseline.coverage_percent)} → "
            f"{percent(view.total.coverage_percent)} · supplied emissions "
            f"{tonnes(view.baseline.financed_emissions.total_tco2e)} → "
            f"{tonnes(view.total.financed_emissions.total_tco2e)} tCO₂e"
        )

    gross, covered, coverage = st.columns(3)
    uncovered, complete, supplied = st.columns(3)
    total = view.total
    gross.metric("Gross exposure", gbp(total.gross_exposure_gbp))
    covered.metric("Covered exposure", gbp(total.covered_exposure_gbp))
    coverage.metric("Exposure coverage", percent(total.coverage_percent))
    uncovered.metric("Uncovered exposure", gbp(total.uncovered_exposure_gbp))
    complete.metric("Complete loans", f"{total.complete_loan_count}/{total.loan_count}")
    supplied.metric("Supplied emissions (tCO₂e)", tonnes(total.financed_emissions.total_tco2e)
                    if total.complete_loan_count else "Unavailable")
    st.caption("Coverage uses gross exposure with all three numeric scopes. Evidence and methodology still need review.")
    _charts(view)

    st.subheader("Illustrative IFRS 7 exposure extract")
    st.dataframe(
        [{"Sub-sector": row["subsector"], "Loan count": row["loan_count"],
          "Gross exposure": gbp(row["gross_exposure_gbp"])} for row in exposure_extract(view)],
        hide_index=True,
    )
    st.subheader("Illustrative IFRS S2 financed-emissions extract")
    st.dataframe(
        [{
            "Sub-sector": row["subsector"], "Asset class": row["asset_class"],
            "Gross exposure": gbp(row["gross_exposure_gbp"]), "Covered exposure": gbp(row["covered_exposure_gbp"]),
            "Coverage": percent(row["coverage_pct"]),
            "Scope 1 (tCO₂e)": tonnes(row["scope_1_tco2e"], empty="Unavailable"),
            "Scope 2 (tCO₂e)": tonnes(row["scope_2_tco2e"], empty="Unavailable"),
            "Scope 3 (tCO₂e)": tonnes(row["scope_3_tco2e"], empty="Unavailable"),
            "Total (tCO₂e)": tonnes(row["total_financed_emissions_tco2e"], empty="Unavailable"),
        } for row in emissions_extract(view)],
        hide_index=True,
    )
    st.caption("Supplied financed emissions are bank Scope 3, Category 15, broken down by borrower scope. Figures use the complete-case convention.")
    st.subheader("Reporting gaps")
    _gap_table(view.gaps)
    _trace(view)


def main() -> None:
    st.set_page_config(page_title="ISSB Compass", layout="wide")
    st.title("ISSB Compass | Meridian Bank UK | Manufacturing | 2026")
    st.markdown("**From fragmented legacy data to a shared reporting model**")
    st.caption("Synthetic data. Illustrative extracts only. Compliance assessment is outside the demo scope.")
    try:
        financial, emissions = load_demo_data()
        catalogue = load_target_catalogue()
        loans = map_loans(financial, emissions)
        baseline = build_reporting_view(loans, financial, emissions, None)
        assessment = assess_target(catalogue, financial, emissions, baseline.total)
    except SourceValidationError as error:
        st.error(f"Report preparation stopped. {error}")
        return

    legacy, standardised, gaps, reporting = st.tabs(TABS, default=TABS[0], key="journey_tab")
    with legacy:
        _legacy(financial, emissions, baseline)
    with standardised:
        render_standardised(catalogue, financial, emissions, baseline)
    with gaps:
        _gap_and_automation(assessment, baseline)
    with reporting:
        _reporting(financial, emissions, loans)


if __name__ == "__main__":
    main()
