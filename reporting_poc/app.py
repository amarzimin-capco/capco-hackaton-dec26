"""Local demo of two reporting extracts built from one loan portfolio."""

from dataclasses import asdict
from decimal import Decimal

import streamlit as st

from reporting_poc.gap_analysis import find_emissions_gaps
from reporting_poc.mapping import map_loans
from reporting_poc.reporting import summarise, summarise_by_industry
from reporting_poc.standard_model import FinancedEmissions
from reporting_poc.synthetic_data import EMISSIONS_FILE, LOANS_FILE, load_demo_data
from reporting_poc.validation import reconcile_exposure


def _gbp(amount: Decimal) -> str:
    return f"£{amount:,.2f}".removesuffix(".00")


def _percent(amount: Decimal | None) -> str:
    return "N/A" if amount is None else f"{amount:.1f}%"


def _scope_cells(emissions: FinancedEmissions | None) -> dict[str, str]:
    if emissions is None:
        return {"Scope 1": "—", "Scope 2": "—", "Scope 3": "—"}
    return {
        "Scope 1": f"{emissions.scope_1_tco2e:,f}",
        "Scope 2": f"{emissions.scope_2_tco2e:,f}",
        "Scope 3": f"{emissions.scope_3_tco2e:,f}",
    }


def main() -> None:
    st.set_page_config(page_title="Loan reporting and data gaps", layout="wide")
    st.title("Loan reporting and data gaps")
    st.caption("Illustrative extracts · Fictional lending portfolio · Year ended 31 December 2026")

    try:
        source_loans, source_emissions = load_demo_data()
        reporting_loans = map_loans(source_loans, source_emissions)
        portfolio_by_industry = summarise_by_industry(reporting_loans)
        reconcile_exposure(
            source_loans,
            sum((row.drawn_balance_gbp for row in portfolio_by_industry.values()), Decimal(0)),
        )
    except (OSError, ValueError) as error:
        st.error(f"Unable to prepare the report. {error}")
        return

    industry = st.selectbox("Industry", ["All industries", *portfolio_by_industry])
    loans = [loan for loan in reporting_loans if industry in ("All industries", loan.industry)]
    industries = summarise_by_industry(loans)
    summary = summarise(loans)
    gaps = find_emissions_gaps(loans)

    exposure_metric, coverage_metric, gap_metric = st.columns(3)
    exposure_metric.metric("Drawn loan exposure", _gbp(summary.drawn_balance_gbp))
    coverage_metric.metric(
        "Emissions coverage",
        _percent(summary.coverage_percent),
        help="Share of drawn loan exposure for which all three emissions scopes are supplied.",
    )
    gap_metric.metric(
        "Exposure missing emissions", _gbp(summary.drawn_balance_gbp - summary.covered_balance_gbp)
    )

    exposure_report, emissions_report = st.columns([2, 3])
    with exposure_report:
        st.header("IFRS 7 · Loan exposure")
        st.caption("Drawn balances by industry, before loss allowances.")
        st.dataframe(
            [{"Industry": name, "Drawn exposure": _gbp(row.drawn_balance_gbp)} for name, row in industries.items()],
            hide_index=True,
        )

    with emissions_report:
        st.header("IFRS S2 · Financed emissions")
        st.caption("Bank Scope 3, Category 15, broken down by borrower emissions scope (tCO₂e).")
        st.dataframe(
            [
                {
                    "Industry": name,
                    **_scope_cells(row.financed_emissions),
                    "Covered exposure": _gbp(row.covered_balance_gbp),
                    "Coverage": _percent(row.coverage_percent),
                }
                for name, row in industries.items()
            ],
            hide_index=True,
        )

    st.header("Data gaps")
    if gaps:
        st.dataframe(
            [
                {
                    "Loan ID": gap.loan_id,
                    "Industry": gap.industry,
                    "Affected exposure": _gbp(gap.affected_exposure_gbp),
                    "Action needed": gap.required_action,
                    "Source record": str(gap.source),
                }
                for gap in gaps
            ],
            hide_index=True,
        )
    else:
        st.success("Emissions data is available for every loan in this view.")

    st.header("Trace the source records")
    st.caption("The full portfolio exposure reconciles to the loan extract. Match the records using the loan ID.")
    loan_ids = {loan.loan_id for loan in loans}
    originals, mapped = st.columns([2, 3])
    with originals:
        st.subheader("Original extracts")
        st.markdown(f"**{LOANS_FILE}**")
        st.dataframe([asdict(loan) for loan in source_loans if loan.facility_no in loan_ids], hide_index=True)
        st.markdown(f"**{EMISSIONS_FILE}**")
        visible_emissions = [asdict(record) for record in source_emissions if record.loan_ref in loan_ids]
        if visible_emissions:
            st.dataframe(visible_emissions, hide_index=True)
        else:
            st.info("This view has no matching emissions source records.")

    with mapped:
        st.subheader("Shared reporting model")
        st.dataframe(
            [
                {
                    "Loan ID": loan.loan_id,
                    "Industry": loan.industry,
                    "Drawn exposure": _gbp(loan.drawn_balance_gbp),
                    **_scope_cells(loan.financed_emissions),
                    "Loan source": str(loan.loan_source),
                    "Emissions source": str(loan.emissions_source) if loan.emissions_source else "Missing",
                }
                for loan in loans
            ],
            hide_index=True,
        )


if __name__ == "__main__":
    main()
