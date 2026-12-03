"""Canonical loan records and derived controls for illustrative extracts."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal

MISSING_RECORD_REASON = "No financed-emissions record matched to loan_id"
COVERED = "Covered"
MISSING_RECORD = "No matched record"
PARTIAL_SCOPE = "Partial scope"
SCOPE_LABELS = ("Scope 1", "Scope 2", "Scope 3")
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
    manufacturing_subsector: str
    asset_class: str
    gross_exposure_gbp: Decimal
    currency: str
    reporting_date: date
    maturity_date: date | None
    financial_source_file: str
    financial_source_record_id: str
    financed_emissions: FinancedEmissions
    emissions_reporting_year: int | None = None
    emissions_source: str | None = None
    verification_status: str | None = None
    calculation_method: str | None = None
    emissions_source_file: str | None = None
    emissions_source_record_id: str | None = None
    source_emissions_unit: str | None = None
    scenario_record_id: str | None = None
    simulated_scopes: tuple[str, ...] = ()

    @property
    def matched_emissions_record(self) -> bool:
        return self.emissions_source_record_id is not None

    @property
    def is_emissions_covered(self) -> bool:
        has_inputs = self.matched_emissions_record or self.scenario_record_id is not None
        return has_inputs and self.financed_emissions.total_tco2e is not None

    @property
    def coverage_state(self) -> str:
        if self.is_emissions_covered:
            return COVERED
        return PARTIAL_SCOPE if self.matched_emissions_record else MISSING_RECORD

    @property
    def missing_scopes(self) -> tuple[str, ...]:
        return tuple(label for label, value in zip(SCOPE_LABELS, self.financed_emissions.scopes, strict=True) if value is None)

    def scope_origin(self, label: str, value: Decimal | None) -> str | None:
        if value is None:
            return None
        return self.scenario_record_id if label in self.simulated_scopes else self.emissions_source_record_id

    @property
    def gap_reason(self) -> str | None:
        if self.is_emissions_covered:
            return None
        if not self.matched_emissions_record:
            return MISSING_RECORD_REASON
        return f"Matched record is missing {', '.join(self.missing_scopes)}"

    @property
    def data_needed(self) -> str | None:
        if self.is_emissions_covered:
            return None
        if not self.matched_emissions_record:
            return EMISSIONS_NEEDED
        return f"Supply {', '.join(self.missing_scopes)} financed emissions and supporting evidence."
