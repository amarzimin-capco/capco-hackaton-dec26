"""Both report extracts, gaps, and trace records for one selected loan set."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from reporting_poc.gap_analysis import EmissionsGap, find_emissions_gaps
from reporting_poc.legacy_model import SourceTable
from reporting_poc.standard_model import FinancedEmissions, ReportingLoan

ZERO = Decimal(0)


@dataclass(frozen=True)
class ExposureSummary:
    loan_count: int
    gross_exposure_gbp: Decimal
    covered_exposure_gbp: Decimal
    financed_emissions: FinancedEmissions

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
    total: ExposureSummary
    by_industry: dict[str, ExposureSummary]
    gaps: tuple[EmissionsGap, ...]
    traces: tuple[LoanTrace, ...]


def filter_loans(loans: tuple[ReportingLoan, ...], industry: str | None) -> tuple[ReportingLoan, ...]:
    if industry is None:
        return loans
    return tuple(loan for loan in loans if loan.industry == industry)


def summarise(loans: tuple[ReportingLoan, ...]) -> ExposureSummary:
    covered = [loan for loan in loans if loan.is_emissions_covered]
    emissions = FinancedEmissions(None, None, None)
    if covered:
        by_scope = zip(*(loan.financed_emissions.scopes for loan in covered), strict=True)
        emissions = FinancedEmissions(*(sum((value for value in scope if value is not None), ZERO) for scope in by_scope))
    return ExposureSummary(
        len(loans),
        sum((loan.gross_exposure_gbp for loan in loans), ZERO),
        sum((loan.gross_exposure_gbp for loan in covered), ZERO),
        emissions,
    )


def summarise_by_industry(loans: tuple[ReportingLoan, ...]) -> dict[str, ExposureSummary]:
    groups = defaultdict(list)
    for loan in loans:
        groups[loan.industry].append(loan)
    return {industry: summarise(tuple(groups[industry])) for industry in sorted(groups)}


def exposure_extract(view: ReportingView) -> list[dict]:
    return [
        {"industry": industry, "loan_count": summary.loan_count, "gross_exposure_gbp": summary.gross_exposure_gbp}
        for industry, summary in view.by_industry.items()
    ]


def emissions_extract(view: ReportingView) -> list[dict]:
    return [
        {
            "industry": industry,
            "gross_exposure_gbp": summary.gross_exposure_gbp,
            "covered_exposure_gbp": summary.covered_exposure_gbp,
            "coverage_pct": summary.coverage_percent,
            "scope_1_tco2e": summary.financed_emissions.scope_1_tco2e,
            "scope_2_tco2e": summary.financed_emissions.scope_2_tco2e,
            "scope_3_tco2e": summary.financed_emissions.scope_3_tco2e,
            "total_financed_emissions_tco2e": summary.financed_emissions.total_tco2e,
        }
        for industry, summary in view.by_industry.items()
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


def build_reporting_view(
    loans: tuple[ReportingLoan, ...], financial: SourceTable, emissions: SourceTable, industry: str | None
) -> ReportingView:
    selected = filter_loans(loans, industry)
    return ReportingView(
        summarise(selected),
        summarise_by_industry(selected),
        find_emissions_gaps(selected),
        trace_loans(selected, financial, emissions),
    )
