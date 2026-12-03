"""List exposure that needs emissions data before it can be covered."""

from dataclasses import dataclass
from decimal import Decimal

from reporting_poc.standard_model import ReportingLoan, SourceRecord


@dataclass(frozen=True)
class EmissionsGap:
    loan_id: str
    industry: str
    affected_exposure_gbp: Decimal
    required_action: str
    source: SourceRecord


def find_emissions_gaps(loans: list[ReportingLoan]) -> list[EmissionsGap]:
    gaps = []
    for loan in loans:
        if loan.financed_emissions is not None:
            continue
        if loan.emissions_source is None:
            action = "Supply a financed emissions record for this loan."
        else:
            action = "Complete the missing emissions scopes in the source record."
        gaps.append(
            EmissionsGap(
                loan.loan_id,
                loan.industry,
                loan.drawn_balance_gbp,
                action,
                loan.emissions_source or loan.loan_source,
            )
        )
    return gaps
