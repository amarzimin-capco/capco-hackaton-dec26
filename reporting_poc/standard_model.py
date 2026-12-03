"""Canonical loan records and derived controls for illustrative extracts."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

MISSING_RECORD_REASON = "No financed-emissions record matched to loan_id"
EMISSIONS_NEEDED = (
    "Scope 1, Scope 2 and Scope 3 financed emissions in tCO2e, "
    "source, verification status and calculation method"
)


@dataclass(frozen=True)
class FinancedEmissions:
    scope_1_tco2e: Decimal | None
    scope_2_tco2e: Decimal | None
    scope_3_tco2e: Decimal | None

    @property
    def scopes(self) -> tuple[Decimal | None, Decimal | None, Decimal | None]:
        return self.scope_1_tco2e, self.scope_2_tco2e, self.scope_3_tco2e

    @property
    def total_tco2e(self) -> Decimal | None:
        scope_1, scope_2, scope_3 = self.scopes
        if scope_1 is None or scope_2 is None or scope_3 is None:
            return None
        return scope_1 + scope_2 + scope_3


@dataclass(frozen=True)
class ReportingLoan:
    loan_id: str
    borrower_id: str
    borrower_name: str
    industry: str
    asset_class: str
    gross_exposure_gbp: Decimal
    currency: str
    reporting_date: date
    financial_source_file: str
    financial_source_record_id: str
    financed_emissions: FinancedEmissions
    emissions_reporting_year: int | None = None
    emissions_source: str | None = None
    verification_status: str | None = None
    calculation_method: str | None = None
    emissions_source_file: str | None = None
    emissions_source_record_id: str | None = None
    scenario_record_id: str | None = None

    @property
    def is_emissions_covered(self) -> bool:
        return bool(self.emissions_source_record_id or self.scenario_record_id) and all(
            scope is not None for scope in self.financed_emissions.scopes
        )

    @property
    def gap_reason(self) -> str | None:
        if self.is_emissions_covered:
            return None
        if self.emissions_source_record_id is None:
            return MISSING_RECORD_REASON
        return "Matched financed-emissions record has blank scope values"

    @property
    def data_needed(self) -> str | None:
        return None if self.is_emissions_covered else EMISSIONS_NEEDED
