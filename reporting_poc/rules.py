"""Shared executable rules and labels for the standardisation explorer."""

from decimal import Decimal

from reporting_poc.validation import SourceValidationError

INDUSTRY_RULE = "industry_code"
SUBSECTOR_RULE = "subsector_code"
UNIT_RULE = "emissions_unit"
INDUSTRIES = {"MFG": "Manufacturing"}
SUBSECTORS = {
    "MCH": "Industrial machinery",
    "MET": "Metals and fabricated products",
    "AUT": "Automotive components",
    "PKG": "Packaging and materials",
}
UNITS_TO_TONNES = {"kgCO2e": Decimal("0.001"), "tCO2e": Decimal(1)}
RULE_LABELS = {
    INDUSTRY_RULE: "Translate the legacy industry code",
    SUBSECTOR_RULE: "Translate the illustrative Manufacturing sub-sector code",
    UNIT_RULE: "Convert kgCO2e to tCO2e by dividing by 1,000. Keep tonne values, zeros and blanks.",
}


def translate_code(rule: str, code: str, source: str, loan_id: str) -> str:
    choices = INDUSTRIES if rule == INDUSTRY_RULE else SUBSECTORS
    field = "legacy_industry_code" if rule == INDUSTRY_RULE else "legacy_subsector_code"
    try:
        return choices[code.strip()]
    except KeyError as error:
        raise SourceValidationError(source, field, f"unknown code {code!r} for {loan_id}") from error


def unit_factor(unit: str, source: str, loan_id: str) -> Decimal:
    try:
        return UNITS_TO_TONNES[unit]
    except KeyError as error:
        raise SourceValidationError(source, "emissions_unit", f"unsupported unit {unit!r} for {loan_id}") from error
