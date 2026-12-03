"""Aggregate illustrative IFRS 7 and IFRS S2 figures from shared records."""

from collections import defaultdict
from dataclasses import dataclass
from decimal import Decimal

from reporting_poc.standard_model import FinancedEmissions, ReportingLoan


@dataclass(frozen=True)
class ExposureSummary:
    drawn_balance_gbp: Decimal
    covered_balance_gbp: Decimal
    financed_emissions: FinancedEmissions | None

    @property
    def coverage_percent(self) -> Decimal | None:
        if self.drawn_balance_gbp == 0:
            return None
        return 100 * self.covered_balance_gbp / self.drawn_balance_gbp


def summarise(loans: list[ReportingLoan]) -> ExposureSummary:
    exposure = Decimal(0)
    covered = Decimal(0)
    emissions = []
    for loan in loans:
        exposure += loan.drawn_balance_gbp
        if loan.financed_emissions is not None:
            covered += loan.drawn_balance_gbp
            emissions.append(loan.financed_emissions)

    financed_emissions = None
    if emissions:
        financed_emissions = FinancedEmissions(
            sum((record.scope_1_tco2e for record in emissions), Decimal(0)),
            sum((record.scope_2_tco2e for record in emissions), Decimal(0)),
            sum((record.scope_3_tco2e for record in emissions), Decimal(0)),
        )
    return ExposureSummary(exposure, covered, financed_emissions)


def summarise_by_industry(loans: list[ReportingLoan]) -> dict[str, ExposureSummary]:
    by_industry = defaultdict(list)
    for loan in loans:
        by_industry[loan.industry].append(loan)
    return {industry: summarise(by_industry[industry]) for industry in sorted(by_industry)}
