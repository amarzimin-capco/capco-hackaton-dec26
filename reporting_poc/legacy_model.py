"""Original CSV records, including headers and source metadata."""

from dataclasses import dataclass

LOANS_FILE = "ifrs_legacy_financials.csv"
EMISSIONS_FILE = "issb_legacy_sustainability.csv"
SCOPE_COLUMNS = (
    "scope_1_financed_emissions",
    "scope_2_financed_emissions",
    "scope_3_financed_emissions",
)
LOAN_COLUMNS = (
    "source_file", "source_record_id", "bank_id", "bank_name", "portfolio_year",
    "reporting_date", "loan_id", "borrower_id", "borrower_name", "legacy_industry_code",
    "legacy_subsector_code", "asset_class", "gross_exposure_gbp", "currency", "maturity_date",
)
EMISSIONS_COLUMNS = (
    "source_file", "source_record_id", "bank_id", "portfolio_year", "loan_id",
    "emissions_reporting_year", *SCOPE_COLUMNS, "emissions_unit", "emissions_data_source",
    "verification_status", "calculation_method",
)


@dataclass(frozen=True)
class SourceTable:
    filename: str
    columns: tuple[str, ...]
    rows: tuple[dict[str, str], ...]

    def by_loan_id(self) -> dict[str, dict[str, str]]:
        return {row["loan_id"].strip(): row for row in self.rows}
