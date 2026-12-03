"""Loan-level gaps with exposure impact and remediation detail."""

from dataclasses import dataclass
from decimal import Decimal

from reporting_poc.standard_model import ReportingLoan


@dataclass(frozen=True)
class EmissionsGap:
    loan_id: str
    borrower_name: str
    industry: str
    affected_exposure_gbp: Decimal
    gap_reason: str
    data_needed: str
    financial_source_record_id: str


def find_emissions_gaps(loans: tuple[ReportingLoan, ...]) -> tuple[EmissionsGap, ...]:
    gaps = []
    for loan in loans:
        reason, data_needed = loan.gap_reason, loan.data_needed
        if reason is not None and data_needed is not None:
            gaps.append(EmissionsGap(
                loan.loan_id,
                loan.borrower_name,
                loan.industry,
                loan.gross_exposure_gbp,
                reason,
                data_needed,
                loan.financial_source_record_id,
            ))
    return tuple(gaps)
