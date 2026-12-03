"""Join the legacy extracts and map their records to reporting loans."""

from reporting_poc.legacy_model import LegacyEmissions, LegacyLoan
from reporting_poc.standard_model import FinancedEmissions, ReportingLoan, SourceRecord
from reporting_poc.synthetic_data import EMISSIONS_FILE, LOANS_FILE
from reporting_poc.validation import validate_source_ids

INDUSTRY_NAMES = {"MFG": "Manufacturing", "RTL": "Retail"}


def _complete_emissions(record: LegacyEmissions | None) -> FinancedEmissions | None:
    if record is None:
        return None
    scope_1, scope_2, scope_3 = record.scope_1_tco2e, record.scope_2_tco2e, record.scope_3_tco2e
    if scope_1 is None or scope_2 is None or scope_3 is None:
        return None
    return FinancedEmissions(scope_1, scope_2, scope_3)


def map_loans(loans: list[LegacyLoan], emissions: list[LegacyEmissions]) -> list[ReportingLoan]:
    validate_source_ids(loans, emissions)
    emissions_by_loan = {record.loan_ref: record for record in emissions}
    mapped = []
    for loan in loans:
        if loan.sector_cd not in INDUSTRY_NAMES:
            raise ValueError(f"Unknown industry code {loan.sector_cd!r} for loan {loan.facility_no}")
        emissions_record = emissions_by_loan.get(loan.facility_no)
        emissions_source = None
        if emissions_record is not None:
            emissions_source = SourceRecord(EMISSIONS_FILE, emissions_record.loan_ref)
        mapped.append(
            ReportingLoan(
                loan_id=loan.facility_no,
                industry=INDUSTRY_NAMES[loan.sector_cd],
                drawn_balance_gbp=loan.drawn_gbp,
                financed_emissions=_complete_emissions(emissions_record),
                loan_source=SourceRecord(LOANS_FILE, loan.facility_no),
                emissions_source=emissions_source,
            )
        )
    return mapped
