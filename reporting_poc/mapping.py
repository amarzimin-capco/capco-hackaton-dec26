"""Explicit source mappings and the optional reporting-only scenario."""

from dataclasses import replace
from datetime import date
from decimal import Decimal

from reporting_poc.legacy_model import SCOPE_COLUMNS, SourceTable
from reporting_poc.standard_model import FinancedEmissions, ReportingLoan
from reporting_poc.validation import (
    SourceValidationError,
    parse_amount,
    require_demo_value,
    required_text,
    validate_source_ids,
)

INDUSTRY_NAMES = {"MFG": "Manufacturing", "RTL": "Retail"}
SIMULATED_LOAN_ID = "LN-2026-002"
SIMULATED_RECORD_ID = "SIM-2026-002"


def map_industry(code: str, source: str, loan_id: str) -> str:
    try:
        return INDUSTRY_NAMES[code.strip()]
    except KeyError as error:
        raise SourceValidationError(source, "legacy_industry_code", f"unknown code {code!r} for {loan_id}") from error


def _financial_loan(row: dict[str, str], source: str) -> ReportingLoan:
    loan_id = row["loan_id"].strip()
    exposure = parse_amount(source, "gross_exposure_gbp", row["gross_exposure_gbp"], loan_id)
    if exposure != exposure.to_integral_value():
        raise SourceValidationError(source, "gross_exposure_gbp", f"{exposure} in {loan_id} must be whole GBP")
    reporting_date = require_demo_value(source, "reporting_date", row["reporting_date"], loan_id, "2026-11-30")
    return ReportingLoan(
        loan_id=loan_id,
        borrower_id=row["borrower_id"].strip(),
        borrower_name=required_text(source, "borrower_name", row["borrower_name"], loan_id),
        industry=map_industry(row["legacy_industry_code"], source, loan_id),
        asset_class=require_demo_value(source, "asset_class", row["asset_class"], loan_id, "Corporate loan"),
        gross_exposure_gbp=exposure,
        currency=require_demo_value(source, "currency", row["currency"], loan_id, "GBP"),
        reporting_date=date.fromisoformat(reporting_date),
        financial_source_file=require_demo_value(source, "source_file", row["source_file"], loan_id, source),
        financial_source_record_id=row["source_record_id"].strip(),
        financed_emissions=FinancedEmissions(None, None, None),
    )


def _map_emissions(loan: ReportingLoan, row: dict[str, str], source: str) -> ReportingLoan:
    loan_id = loan.loan_id
    scopes = [
        parse_amount(source, column, row[column], loan_id) if row[column].strip() else None
        for column in SCOPE_COLUMNS
    ]
    year = row["emissions_reporting_year"].strip()
    if year:
        require_demo_value(source, "emissions_reporting_year", year, loan_id, "2026")
    return replace(
        loan,
        financed_emissions=FinancedEmissions(*scopes),
        emissions_reporting_year=int(year) if year else None,
        emissions_source=row["emissions_data_source"].strip() or None,
        verification_status=row["verification_status"].strip() or None,
        calculation_method=row["calculation_method"].strip() or None,
        emissions_source_file=require_demo_value(source, "source_file", row["source_file"], loan_id, source),
        emissions_source_record_id=row["source_record_id"].strip(),
    )


def map_loans(financial: SourceTable, emissions: SourceTable) -> tuple[ReportingLoan, ...]:
    validate_source_ids(financial, emissions)
    emissions_by_loan = emissions.by_loan_id()
    canonical = []
    for row in financial.rows:
        loan = _financial_loan(row, financial.filename)
        if loan.loan_id in emissions_by_loan:
            loan = _map_emissions(loan, emissions_by_loan[loan.loan_id], emissions.filename)
        canonical.append(loan)
    return tuple(canonical)


def simulate_remediation(loans: tuple[ReportingLoan, ...]) -> tuple[ReportingLoan, ...]:
    return tuple(
        replace(
            loan,
            financed_emissions=FinancedEmissions(Decimal(30), Decimal(10), Decimal(60)),
            emissions_reporting_year=2026,
            emissions_source="Hypothetical newly supplied data",
            verification_status="Simulated, unverified",
            calculation_method="Illustrative supplied values",
            scenario_record_id=SIMULATED_RECORD_ID,
        )
        if loan.loan_id == SIMULATED_LOAN_ID and loan.emissions_source_record_id is None
        else loan
        for loan in loans
    )
