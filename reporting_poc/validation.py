"""Checks that protect the report totals from ambiguous source records."""

from decimal import Decimal

from reporting_poc.legacy_model import LegacyEmissions, LegacyLoan
from reporting_poc.synthetic_data import EMISSIONS_FILE, LOANS_FILE


def _unique_ids(ids: list[str], filename: str) -> set[str]:
    seen = set()
    for record_id in ids:
        if not record_id:
            raise ValueError(f"Missing loan ID in {filename}")
        if record_id in seen:
            raise ValueError(f"Duplicate loan ID {record_id} in {filename}")
        seen.add(record_id)
    return seen


def validate_source_ids(loans: list[LegacyLoan], emissions: list[LegacyEmissions]) -> None:
    loan_ids = _unique_ids([loan.facility_no for loan in loans], LOANS_FILE)
    emissions_ids = _unique_ids([record.loan_ref for record in emissions], EMISSIONS_FILE)
    unmatched = emissions_ids - loan_ids
    if unmatched:
        raise ValueError(f"Emissions have no matching loan: {', '.join(sorted(unmatched))}")


def reconcile_exposure(loans: list[LegacyLoan], reported_exposure_gbp: Decimal) -> None:
    source_exposure = sum((loan.drawn_gbp for loan in loans), Decimal(0))
    if source_exposure != reported_exposure_gbp:
        raise ValueError("Reported exposure does not match the loan extract total")
