"""Shared reporting and chart datasets for the selected canonical loans."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from reporting_poc.gap_analysis import EmissionsGap, find_emissions_gaps
from reporting_poc.legacy_model import SourceTable
from reporting_poc.mapping import simulate_remediation
from reporting_poc.rules import SUBSECTORS
from reporting_poc.standard_model import COVERED, MISSING_RECORD, PARTIAL_SCOPE, FinancedEmissions, ReportingLoan

ZERO = Decimal(0)


@dataclass(frozen=True)
class ExposureSummary:
    loan_count: int
    complete_loan_count: int
    gross_exposure_gbp: Decimal
    covered_exposure_gbp: Decimal
    financed_emissions: FinancedEmissions

    @property
    def uncovered_exposure_gbp(self) -> Decimal:
        return self.gross_exposure_gbp - self.covered_exposure_gbp

    @property
    def coverage_percent(self) -> Decimal | None:
        if self.gross_exposure_gbp == 0:
            return None
        return 100 * self.covered_exposure_gbp / self.gross_exposure_gbp


@dataclass(frozen=True)
class LoanTrace:
    canonical: ReportingLoan
    financial_row: dict[str, str]
    original_emissions_row: dict[str, str] | None


@dataclass(frozen=True)
class ReportingView:
    baseline: ExposureSummary
    total: ExposureSummary
    by_subsector: dict[str, ExposureSummary]
    gaps: tuple[EmissionsGap, ...]
    traces: tuple[LoanTrace, ...]
    exposure_by_status: dict[str, Decimal]
    source_mix: dict[str, Decimal]


def filter_loans(loans: tuple[ReportingLoan, ...], subsector: str | None) -> tuple[ReportingLoan, ...]:
    if subsector is None:
        return loans
    return tuple(loan for loan in loans if loan.manufacturing_subsector == subsector)


def summarise(loans: tuple[ReportingLoan, ...]) -> ExposureSummary:
    covered = [loan for loan in loans if loan.is_emissions_covered]
    emissions = FinancedEmissions(None, None, None)
    if covered:
        by_scope = zip(*(loan.financed_emissions.scopes for loan in covered), strict=True)
        emissions = FinancedEmissions(*(sum((value for value in scope if value is not None), ZERO) for scope in by_scope))
    return ExposureSummary(
        len(loans),
        len(covered),
        sum((loan.gross_exposure_gbp for loan in loans), ZERO),
        sum((loan.gross_exposure_gbp for loan in covered), ZERO),
        emissions,
    )


def summarise_by_subsector(loans: tuple[ReportingLoan, ...]) -> dict[str, ExposureSummary]:
    groups = defaultdict(list)
    for loan in loans:
        groups[loan.manufacturing_subsector].append(loan)
    return {name: summarise(tuple(groups[name])) for name in SUBSECTORS.values() if name in groups}


def exposure_extract(view: ReportingView) -> list[dict]:
    return [
        {"subsector": subsector, "loan_count": row.loan_count, "gross_exposure_gbp": row.gross_exposure_gbp}
        for subsector, row in (*view.by_subsector.items(), ("Total", view.total))
    ]


def emissions_extract(view: ReportingView) -> list[dict]:
    return [
        {
            "subsector": subsector,
            "asset_class": "Corporate loan",
            "gross_exposure_gbp": row.gross_exposure_gbp,
            "covered_exposure_gbp": row.covered_exposure_gbp,
            "coverage_pct": row.coverage_percent,
            "scope_1_tco2e": row.financed_emissions.scope_1_tco2e,
            "scope_2_tco2e": row.financed_emissions.scope_2_tco2e,
            "scope_3_tco2e": row.financed_emissions.scope_3_tco2e,
            "total_financed_emissions_tco2e": row.financed_emissions.total_tco2e,
        }
        for subsector, row in (*view.by_subsector.items(), ("Total", view.total))
    ]


def trace_loans(
    loans: tuple[ReportingLoan, ...], financial: SourceTable, emissions: SourceTable
) -> tuple[LoanTrace, ...]:
    financial_by_loan = financial.by_loan_id()
    original_emissions_by_loan = emissions.by_loan_id()
    return tuple(
        LoanTrace(loan, financial_by_loan[loan.loan_id], original_emissions_by_loan.get(loan.loan_id))
        for loan in loans
    )


def _source_category(loan: ReportingLoan) -> str:
    if not loan.is_emissions_covered:
        return "Uncovered"
    if loan.simulated_scopes:
        return "Simulated"
    return loan.emissions_source or "Source unspecified"


def build_reporting_view(
    loans: tuple[ReportingLoan, ...], financial: SourceTable, emissions: SourceTable,
    subsector: str | None, *, simulate: bool = False,
) -> ReportingView:
    baseline_loans = filter_loans(loans, subsector)
    selected = simulate_remediation(baseline_loans) if simulate else baseline_loans
    coverage = dict.fromkeys((COVERED, MISSING_RECORD, PARTIAL_SCOPE), ZERO)
    source_mix = defaultdict(Decimal)
    for loan in selected:
        coverage[loan.coverage_state] += loan.gross_exposure_gbp
        source_mix[_source_category(loan)] += loan.gross_exposure_gbp
    baseline = summarise(baseline_loans)
    return ReportingView(
        baseline,
        summarise(selected) if simulate else baseline,
        summarise_by_subsector(selected),
        find_emissions_gaps(selected),
        trace_loans(selected, financial, emissions),
        coverage,
        dict(source_mix),
    )
