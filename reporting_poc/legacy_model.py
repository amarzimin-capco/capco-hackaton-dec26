"""Records as they appear in the two legacy extracts."""

from dataclasses import dataclass
from decimal import Decimal


@dataclass(frozen=True)
class LegacyLoan:
    facility_no: str
    sector_cd: str
    drawn_gbp: Decimal


@dataclass(frozen=True)
class LegacyEmissions:
    loan_ref: str
    scope_1_tco2e: Decimal | None
    scope_2_tco2e: Decimal | None
    scope_3_tco2e: Decimal | None
