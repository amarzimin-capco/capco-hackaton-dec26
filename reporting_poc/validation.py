"""Fail-fast input checks and reconciliation for the synthetic portfolio."""

from collections import Counter
from decimal import Decimal, InvalidOperation

from reporting_poc.legacy_model import EMISSIONS_COLUMNS, LOAN_COLUMNS, SourceTable


class SourceValidationError(ValueError):
    def __init__(self, source: str, field: str, problem: str):
        super().__init__(f"{source} · {field}: {problem}")


def required_text(source: str, field: str, value: str, record: str) -> str:
    if not value.strip():
        raise SourceValidationError(source, field, f"blank value in {record}")
    return value.strip()


def parse_amount(source: str, field: str, value: str, record: str) -> Decimal:
    try:
        result = Decimal(value.strip())
    except InvalidOperation as error:
        raise SourceValidationError(source, field, f"{value!r} in {record} must be numeric") from error
    if not result.is_finite() or result < 0:
        raise SourceValidationError(
            source, field, f"{value!r} in {record} must be finite and non-negative"
        )
    return result


def require_demo_value(
    source: str, field: str, value: str, record: str, expected: str
) -> str:
    if value.strip() != expected:
        raise SourceValidationError(source, field, f"{value!r} in {record}; expected {expected!r}")
    return expected


def _validate_keys(table: SourceTable, columns: tuple[str, ...], keys: tuple[str, ...]) -> set[str]:
    missing = set(columns) - set(table.columns)
    if missing:
        raise SourceValidationError(table.filename, "columns", f"missing required columns: {', '.join(sorted(missing))}")

    for field in keys:
        ids = [
            required_text(table.filename, field, row[field], f"CSV line {line}")
            for line, row in enumerate(table.rows, start=2)
        ]
        if field in ("loan_id", "source_record_id"):
            duplicates = sorted(value for value, count in Counter(ids).items() if count > 1)
            if duplicates:
                raise SourceValidationError(table.filename, field, f"duplicate IDs: {', '.join(duplicates)}")
    return set(table.by_loan_id())


def validate_source_ids(financial: SourceTable, emissions: SourceTable) -> None:
    shared_keys = ("loan_id", "source_record_id", "bank_id")
    loan_ids = _validate_keys(financial, LOAN_COLUMNS, (*shared_keys, "borrower_id"))
    emissions_ids = _validate_keys(emissions, EMISSIONS_COLUMNS, shared_keys)
    unmatched = emissions_ids - loan_ids
    if unmatched:
        raise SourceValidationError(
            emissions.filename, "loan_id", f"no matching financial loan: {', '.join(sorted(unmatched))}"
        )


def reconcile_exposure(financial: SourceTable, reported_exposure_gbp: Decimal, loan_count: int) -> None:
    if len(financial.rows) != loan_count:
        raise SourceValidationError(
            financial.filename, "loan_id", f"source has {len(financial.rows)} loans but model has {loan_count}"
        )
    source_exposure = sum((Decimal(row["gross_exposure_gbp"]) for row in financial.rows), Decimal(0))
    if source_exposure != reported_exposure_gbp:
        raise SourceValidationError(
            financial.filename,
            "gross_exposure_gbp",
            f"source total {source_exposure} differs from reported total {reported_exposure_gbp}",
        )
