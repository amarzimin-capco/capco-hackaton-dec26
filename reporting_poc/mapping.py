"""Canonical source mapping and the reporting-only remediation scenario."""

from dataclasses import replace
from datetime import date
from decimal import Decimal

from reporting_poc.legacy_model import SCOPE_COLUMNS, SourceTable
from reporting_poc.rules import INDUSTRY_RULE, SUBSECTOR_RULE, translate_code, unit_factor
from reporting_poc.standard_model import FinancedEmissions, ReportingLoan, SCOPE_LABELS
from reporting_poc.validation import (
    SourceValidationError,
    parse_amount,
    reconcile_exposure,
    require_demo_value,
    required_text,
    validate_source_ids,
)


def _check_context(row: dict[str, str], source: str) -> None:
    loan_id = row["loan_id"].strip()
    require_demo_value(source, "bank_id", row["bank_id"], loan_id, "MBUK")
    require_demo_value(source, "portfolio_year", row["portfolio_year"], loan_id, "2026")


def _maturity_date(value: str, source: str, loan_id: str) -> date | None:
    if not value.strip():
        return None
    try:
        parsed = date.fromisoformat(value.strip())
        if parsed.isoformat() == value.strip():
            return parsed
    except ValueError:
        pass
    raise SourceValidationError(source, "maturity_date", f"{value!r} in {loan_id} must be an ISO date")


def _financial_loan(row: dict[str, str], source: str) -> ReportingLoan:
    _check_context(row, source)
    loan_id = row["loan_id"].strip()
    exposure = parse_amount(source, "gross_exposure_gbp", row["gross_exposure_gbp"], loan_id)
    if exposure != exposure.to_integral_value():
        raise SourceValidationError(source, "gross_exposure_gbp", f"{exposure} in {loan_id} must be whole GBP")
    reporting_date = require_demo_value(source, "reporting_date", row["reporting_date"], loan_id, "2026-11-30")
    require_demo_value(source, "bank_name", row["bank_name"], loan_id, "Meridian Bank UK")
    return ReportingLoan(
        loan_id=loan_id,
        borrower_id=row["borrower_id"].strip(),
        borrower_name=required_text(source, "borrower_name", row["borrower_name"], loan_id),
        industry=translate_code(INDUSTRY_RULE, row["legacy_industry_code"], source, loan_id),
        manufacturing_subsector=translate_code(SUBSECTOR_RULE, row["legacy_subsector_code"], source, loan_id),
        asset_class=require_demo_value(source, "asset_class", row["asset_class"], loan_id, "Corporate loan"),
        gross_exposure_gbp=exposure,
        currency=require_demo_value(source, "currency", row["currency"], loan_id, "GBP"),
        reporting_date=date.fromisoformat(reporting_date),
        maturity_date=_maturity_date(row["maturity_date"], source, loan_id),
        financial_source_file=require_demo_value(source, "source_file", row["source_file"], loan_id, source),
        financial_source_record_id=row["source_record_id"].strip(),
        financed_emissions=FinancedEmissions(None, None, None),
    )


def _map_emissions(loan: ReportingLoan, row: dict[str, str], source: str) -> ReportingLoan:
    _check_context(row, source)
    loan_id = loan.loan_id
    unit = row["emissions_unit"].strip()
    factor = unit_factor(unit, source, loan_id)
    scopes = [
        parse_amount(source, column, row[column], loan_id) * factor if row[column].strip() != "" else None
        for column in SCOPE_COLUMNS
    ]
    year = require_demo_value(source, "emissions_reporting_year", row["emissions_reporting_year"], loan_id, "2026")
    return replace(
        loan,
        financed_emissions=FinancedEmissions(*scopes),
        emissions_reporting_year=int(year),
        emissions_source=row["emissions_data_source"].strip() or None,
        verification_status=row["verification_status"].strip() or None,
        calculation_method=row["calculation_method"].strip() or None,
        emissions_source_file=require_demo_value(source, "source_file", row["source_file"], loan_id, source),
        emissions_source_record_id=row["source_record_id"].strip(),
        source_emissions_unit=unit,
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
    exposure = sum((loan.gross_exposure_gbp for loan in canonical), Decimal(0))
    reconcile_exposure(financial, exposure, len(canonical))
    return tuple(canonical)


def simulate_remediation(loans: tuple[ReportingLoan, ...]) -> tuple[ReportingLoan, ...]:
    scenario = []
    for loan in loans:
        if loan.loan_id == "LN-2026-002" and not loan.matched_emissions_record:
            loan = replace(
                loan,
                financed_emissions=FinancedEmissions(Decimal(30), Decimal(10), Decimal(60)),
                scenario_record_id="SIM-2026-002",
                simulated_scopes=SCOPE_LABELS,
            )
        elif loan.loan_id == "LN-2026-007" and loan.missing_scopes == ("Scope 3",):
            loan = replace(
                loan,
                financed_emissions=replace(loan.financed_emissions, scope_3_tco2e=Decimal(44)),
                scenario_record_id="SIM-2026-007",
                simulated_scopes=("Scope 3",),
            )
        scenario.append(loan)
    return tuple(scenario)
