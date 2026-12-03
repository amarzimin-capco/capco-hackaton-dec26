"""ISSB Compass: from original records and target fields to illustrative extracts."""

from collections import Counter
from decimal import Decimal

import streamlit as st

from reporting_poc.assessment import AUTOMATION_OPPORTUNITIES, FieldAssessment, assess_target
from reporting_poc.gap_analysis import EmissionsGap, find_emissions_gaps
from reporting_poc.legacy_model import SCOPE_COLUMNS, SourceTable
from reporting_poc.mapping import INDUSTRY_NAMES, map_loans, simulate_remediation
from reporting_poc.reporting import (
    LoanTrace,
    ReportingView,
    build_reporting_view,
    emissions_extract,
    exposure_extract,
    summarise,
    summarise_by_industry,
)
from reporting_poc.standard_model import FinancedEmissions, ReportingLoan
from reporting_poc.synthetic_data import load_demo_data
from reporting_poc.target_model import ENTITIES, MAPPING_ACTIONS, TargetCatalogue, load_target_catalogue
from reporting_poc.validation import SourceValidationError, reconcile_exposure

SCOPE_LABELS = ("Scope 1", "Scope 2", "Scope 3")
TABS = ("Legacy data", "Ideal data model", "Gap & automation", "Reporting")


def _gbp(amount: Decimal) -> str:
    return f"£{amount:,.0f}"


def _percent(amount: Decimal | None) -> str:
    return "N/A" if amount is None else f"{amount:.1f}%"


def _emissions(amount: Decimal | None) -> str:
    return "Missing" if amount is None else f"{amount:,.1f}"


def _scope_cells(scopes: FinancedEmissions) -> dict[str, str]:
    return {label: _emissions(value) for label, value in zip(SCOPE_LABELS, scopes.scopes, strict=True)}


def _source_profile(source: SourceTable) -> list[dict]:
    return [
        {
            "Source column": column,
            "Populated records": sum(bool(row[column].strip()) for row in source.rows),
            "Total records": len(source.rows),
        }
        for column in source.columns
    ]


def _render_legacy(
    financial: SourceTable, emissions: SourceTable, loans: tuple[ReportingLoan, ...]
) -> None:
    st.header("Two legacy sources feed the same portfolio")
    st.caption("The financial extract defines the portfolio. The sustainability extract supplies financed emissions.")
    financial_panel, emissions_panel = st.columns(2)

    with financial_panel.container(border=True):
        st.subheader("Financial source")
        st.code(financial.filename, language=None)
        st.write(f"**{len(financial.rows)} loan records** · {len(financial.columns)} columns")
        st.dataframe(
            [
                {
                    "Loan ID": row["loan_id"],
                    "Legacy industry code": row["legacy_industry_code"],
                    "Gross exposure": _gbp(Decimal(row["gross_exposure_gbp"])),
                }
                for row in financial.rows
            ],
            hide_index=True,
        )
        with st.expander("Financial source columns and profile"):
            st.dataframe(financial.rows, hide_index=True, key="original_financial")
            st.dataframe(_source_profile(financial), hide_index=True, key="financial_profile")

    with emissions_panel.container(border=True):
        st.subheader("Sustainability source")
        st.code(emissions.filename, language=None)
        st.write(f"**{len(emissions.rows)} emissions records** · {len(emissions.columns)} columns")
        st.dataframe(
            [
                {
                    "Loan ID": row["loan_id"],
                    **{
                        label: _emissions(Decimal(row[column])) if row[column].strip() else "Missing"
                        for label, column in zip(SCOPE_LABELS, SCOPE_COLUMNS, strict=True)
                    },
                }
                for row in emissions.rows
            ],
            hide_index=True,
        )
        st.caption("Supplied financed emissions in tCO₂e")
        with st.expander("Sustainability source columns and profile"):
            st.dataframe(emissions.rows, hide_index=True, key="original_emissions")
            st.dataframe(_source_profile(emissions), hide_index=True, key="emissions_profile")

    baseline = summarise(loans)
    gap_exposure = baseline.gross_exposure_gbp - baseline.covered_exposure_gbp
    if gap_exposure:
        st.info(f"{_gbp(gap_exposure)} of loan exposure has incomplete financed-emissions inputs.")


def _render_ideal(catalogue: TargetCatalogue) -> None:
    st.header("Independent target model")
    st.caption(
        "Proposed technical design. Integration keys, source lineage and reporting controls are implementation choices."
    )

    left, middle, right = st.columns(3)
    with left.container(border=True):
        st.markdown("**Borrower**")
        st.caption("Borrower ID, name and readable industry")
    with middle.container(border=True):
        st.markdown("**Financial exposure**")
        st.caption("Loan ID, borrower ID, asset class and gross exposure")
    with right.container(border=True):
        st.markdown("**Financed emissions**")
        st.caption("Loan ID, supplied scope values and evidence metadata")

    st.caption("Each borrower can have multiple loans. Each loan can have zero or one emissions record.")
    with st.container(border=True):
        st.markdown("**Shared canonical loan model**")
        st.write("Retain source lineage and apply reporting controls for coverage, gaps and reconciliation.")
        st.caption("Feeds the illustrative IFRS 7 exposure and IFRS S2 financed-emissions extracts.")

    entity = st.selectbox("Target entity", ("All entities", *ENTITIES), key="target_entity")
    st.caption(f"{len(catalogue.fields)} selected target elements · catalogue v{catalogue.version}")
    st.dataframe(
        [
            {
                "Entity": field.entity,
                "Target field": field.field,
                "Definition": field.definition,
                "Data type": field.data_type,
                "Unit": field.unit,
                "Grain": field.grain,
                "Validation": field.validation,
                "Reporting relevance": field.reporting_relevance,
            }
            for field in catalogue.fields
            if entity in ("All entities", field.entity)
        ],
        hide_index=True,
        key="target_catalogue",
    )
    st.markdown(" · ".join(f"[{name}]({catalogue.references[name]})" for name in ("IFRS 7", "IFRS S2")))


def _render_gap_table(gaps: tuple[EmissionsGap, ...], key: str) -> None:
    if not gaps:
        st.success("All loans in this view have all three scope inputs.")
        return
    st.dataframe(
        [
            {
                "Loan ID": gap.loan_id,
                "Borrower": gap.borrower_name,
                "Industry": gap.industry,
                "Affected exposure": _gbp(gap.affected_exposure_gbp),
                "Gap reason": gap.gap_reason,
                "Data needed": gap.data_needed,
                "Financial source ID": gap.financial_source_record_id,
            }
            for gap in gaps
        ],
        hide_index=True,
        key=key,
    )


def _assessment_row(row: FieldAssessment) -> dict:
    if row.column_present is None:
        structural = "Derived"
    elif row.column_present:
        structural = "Column present"
    else:
        structural = "Column missing"
    populated = "N/A"
    if row.populated_loan_count is not None:
        populated = f"{row.populated_loan_count}/{row.total_loan_count}"
    return {
        "Source": row.target.source_file,
        "Source field": row.target.source_field,
        "Target field": row.target.field,
        "Mapping action": row.action,
        "Structural availability": structural,
        "Loans with a value": populated,
        "Transformation": row.target.transformation,
        "Recommended action": row.recommendation,
    }


def _render_assessment(assessment: tuple[FieldAssessment, ...], baseline: tuple[ReportingLoan, ...]) -> None:
    st.header("Source-to-target assessment")
    st.caption("Baseline comparison uses the original CSVs. Column availability and record completeness are tracked separately.")
    counts = Counter(row.action for row in assessment)
    for column, action in zip(st.columns(4), MAPPING_ACTIONS[:-1], strict=True):
        column.metric(action, counts[action])

    action = st.selectbox("Mapping action", ("All actions", *MAPPING_ACTIONS), key="mapping_action")
    missing_records = st.checkbox("Only fields with missing records", key="missing_records")
    visible = [
        _assessment_row(row) for row in assessment
        if action in ("All actions", row.action) and (not missing_records or row.missing_loan_ids)
    ]
    if visible:
        st.dataframe(visible, hide_index=True, key="field_assessment")
    else:
        st.info("No fields match these filters.")

    gaps = find_emissions_gaps(baseline)
    missing_fields = sum(bool(row.missing_loan_ids) for row in assessment)
    st.subheader("Record-level gaps")
    st.write(f"**Affected target fields** {missing_fields} · **Loans with gaps** {len(gaps)}")
    _render_gap_table(gaps, "baseline_gaps")
    st.caption("Reporting owners must review the verification and calculation method of supplied evidence.")

    st.subheader("Automation opportunities")
    st.dataframe(
        [
            {
                "Process": item.process,
                "Current manual work": item.manual_challenge,
                "Automated approach": item.approach,
                "Status": item.status,
                "Human or external dependency": item.dependency,
            }
            for item in AUTOMATION_OPPORTUNITIES
        ],
        hide_index=True,
        key="automation_matrix",
    )


def _reset_simulation() -> None:
    st.session_state.simulate_remediation = False


def _trace_fields(values: dict, key: str) -> None:
    st.dataframe(
        [{"Field": name, "Value": str(value) if value is not None else "Missing"} for name, value in values.items()],
        hide_index=True,
        key=key,
    )


def _render_trace(traces: tuple[LoanTrace, ...]) -> None:
    st.subheader("Trace a result back to source")
    st.caption("Every row below contributes to exposure. Only covered rows contribute emissions and covered exposure.")
    st.dataframe(
        [
            {
                "Loan ID": loan.loan_id,
                "Industry": loan.industry,
                "Exposure contribution": _gbp(loan.gross_exposure_gbp),
                "Financial source ID": loan.financial_source_record_id,
                "Original emissions ID": loan.emissions_source_record_id or "Missing",
                "Hypothetical record ID": loan.scenario_record_id or "",
                "Coverage": "Covered" if loan.is_emissions_covered else "Uncovered",
            }
            for loan in (trace.canonical for trace in traces)
        ],
        hide_index=True,
        key="contributing_loans",
    )
    if not traces:
        return

    by_loan = {trace.canonical.loan_id: trace for trace in traces}
    default = next((index for index, trace in enumerate(traces) if not trace.canonical.is_emissions_covered), 0)
    selected = st.selectbox("Loan to trace", tuple(by_loan), index=default, key="trace_loan")
    trace = by_loan[selected]
    loan = trace.canonical
    original_financial, original_emissions, canonical = st.columns(3)
    with original_financial.container(border=True):
        st.markdown("**Original financial record**")
        _trace_fields(trace.financial_row, "trace_financial")
    with original_emissions.container(border=True):
        st.markdown("**Original emissions record**")
        if trace.original_emissions_row is None:
            st.info("No matching original emissions record.")
        else:
            _trace_fields(trace.original_emissions_row, "trace_emissions")
    with canonical.container(border=True):
        st.markdown("**Canonical reporting record**")
        _trace_fields(
            {
                "Loan ID": loan.loan_id,
                "Borrower": f"{loan.borrower_name} ({loan.borrower_id})",
                "Industry": loan.industry,
                "Asset class": loan.asset_class,
                "Gross exposure": _gbp(loan.gross_exposure_gbp),
                "Reporting date": loan.reporting_date.isoformat(),
                **_scope_cells(loan.financed_emissions),
                "Emissions reporting year": loan.emissions_reporting_year,
                "Covered": "Yes" if loan.is_emissions_covered else "No",
                "Financial source file": loan.financial_source_file,
                "Financial source ID": loan.financial_source_record_id,
                "Original emissions file": loan.emissions_source_file,
                "Original emissions ID": loan.emissions_source_record_id,
                "Effective emissions source": loan.emissions_source,
                "Hypothetical record ID": loan.scenario_record_id,
                "Verification": loan.verification_status,
                "Calculation method": loan.calculation_method,
                **({"Gap reason": loan.gap_reason, "Data needed": loan.data_needed} if loan.gap_reason else {}),
            },
            "trace_canonical",
        )


def _render_reporting(
    financial: SourceTable, emissions: SourceTable, baseline: tuple[ReportingLoan, ...]
) -> None:
    st.header("Two illustrative extracts from one loan model")
    scenario, reset = st.columns([3, 1])
    simulate = scenario.toggle("Simulate supplying the missing record", key="simulate_remediation")
    reset.button("Reset to baseline", on_click=_reset_simulation, disabled=not simulate, key="reset_simulation")
    if simulate:
        st.warning(
            "Hypothetical, unverified record SIM-2026-002 supplies 30.0 / 10.0 / 60.0 tCO₂e. "
            "The higher total reflects newly supplied data. Environmental performance is outside this scenario."
        )

    selection = st.selectbox("Industry", ("All", *INDUSTRY_NAMES.values()), key="report_industry")
    industry = None if selection == "All" else selection
    loans = simulate_remediation(baseline) if simulate else baseline
    view = build_reporting_view(loans, financial, emissions, industry)

    exposure, covered, coverage, emissions_kpi = st.columns(4)
    exposure.metric("Gross exposure", _gbp(view.total.gross_exposure_gbp))
    covered.metric("Covered exposure", _gbp(view.total.covered_exposure_gbp))
    coverage.metric(
        "Emissions-data coverage", _percent(view.total.coverage_percent),
        help="Gross exposure of loans with all three numeric scopes divided by gross exposure in this view.",
    )
    emissions_kpi.metric("Supplied emissions (tCO₂e)", _emissions(view.total.financed_emissions.total_tco2e))

    _render_extracts(view)
    st.subheader("Reporting data gaps")
    _render_gap_table(view.gaps, "reporting_gaps")
    _render_trace(view.traces)


def _render_extracts(view: ReportingView) -> None:
    st.subheader("Illustrative IFRS 7 exposure extract")
    st.dataframe(
        [
            {"Industry": row["industry"], "Loan count": row["loan_count"], "Gross exposure": _gbp(row["gross_exposure_gbp"])}
            for row in exposure_extract(view)
        ],
        hide_index=True,
        key="exposure_extract",
    )

    st.subheader("Illustrative IFRS S2 financed-emissions extract")
    st.caption("Bank Scope 3, Category 15, with supplied financed emissions shown by borrower scope in tCO₂e.")
    st.dataframe(
        [
            {
                "Industry": row["industry"],
                "Gross exposure": _gbp(row["gross_exposure_gbp"]),
                "Covered exposure": _gbp(row["covered_exposure_gbp"]),
                "Coverage": _percent(row["coverage_pct"]),
                "Scope 1 (tCO₂e)": _emissions(row["scope_1_tco2e"]),
                "Scope 2 (tCO₂e)": _emissions(row["scope_2_tco2e"]),
                "Scope 3 (tCO₂e)": _emissions(row["scope_3_tco2e"]),
                "Total (tCO₂e)": _emissions(row["total_financed_emissions_tco2e"]),
            }
            for row in emissions_extract(view)
        ],
        hide_index=True,
        key="emissions_extract",
    )

    if view.by_industry:
        exposure_chart, emissions_chart = st.columns(2)
        with exposure_chart:
            st.markdown("**Exposure and data coverage by industry**")
            st.bar_chart(
                [
                    {
                        "Industry": industry,
                        "Gross exposure": int(summary.gross_exposure_gbp),
                        "Covered exposure": int(summary.covered_exposure_gbp),
                    }
                    for industry, summary in view.by_industry.items()
                ],
                x="Industry",
                y=["Gross exposure", "Covered exposure"],
                y_label="GBP",
                stack=False,
                height=200,
            )
        with emissions_chart:
            st.markdown("**Supplied financed emissions by scope**")
            scopes = [
                {"Scope": label, "Emissions": float(value)}
                for label, value in zip(SCOPE_LABELS, view.total.financed_emissions.scopes, strict=True)
                if value is not None
            ]
            if scopes:
                st.bar_chart(scopes, x="Scope", y="Emissions", y_label="tCO₂e", height=200)
            else:
                st.info("No covered emissions data in this view.")


def main() -> None:
    st.set_page_config(page_title="ISSB Compass", layout="wide")
    st.title("ISSB Compass")
    st.caption("Synthetic data. Illustrative extracts only. Compliance assessment is outside the demo scope.")

    try:
        financial, emissions = load_demo_data()
        catalogue = load_target_catalogue()
        baseline = map_loans(financial, emissions)
        assessment = assess_target(catalogue, financial, emissions)
        by_industry = summarise_by_industry(baseline)
        reconcile_exposure(
            financial, sum((row.gross_exposure_gbp for row in by_industry.values()), Decimal(0))
        )
    except SourceValidationError as error:
        st.error(f"Report preparation stopped. {error}")
        return

    if financial.rows:
        first = financial.rows[0]
        st.markdown(f"**{first['bank_name']}** · Financial reporting date {first['reporting_date']}")
    st.caption("Legacy sources → Independent target model and gap analysis → Traceable reporting")
    legacy, ideal, gaps, reporting = st.tabs(TABS, default=TABS[0], key="journey_tab")
    with legacy:
        _render_legacy(financial, emissions, baseline)
    with ideal:
        _render_ideal(catalogue)
    with gaps:
        _render_assessment(assessment, baseline)
    with reporting:
        _render_reporting(financial, emissions, baseline)


if __name__ == "__main__":
    main()
