"""Shared loan records for the two illustrative reporting extracts."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class SourceRecord:
    filename: str
    record_id: str

    def __str__(self) -> str:
        return f"{self.filename} / {self.record_id}"


@dataclass(frozen=True)
class FinancedEmissions:
    scope_1_tco2e: Decimal
    scope_2_tco2e: Decimal
    scope_3_tco2e: Decimal


@dataclass(frozen=True)
class ReportingLoan:
    loan_id: str
    industry: str
    drawn_balance_gbp: Decimal
    financed_emissions: FinancedEmissions | None
    loan_source: SourceRecord
    emissions_source: SourceRecord | None
