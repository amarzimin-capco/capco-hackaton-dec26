"""Display formatting shared by the Streamlit tabs."""

from decimal import Decimal


def gbp(amount: Decimal) -> str:
    return f"£{amount:,.0f}"


def percent(amount: Decimal | None) -> str:
    return "Unavailable" if amount is None else f"{amount:.1f}%"


def tonnes(amount: Decimal | None, *, empty: str = "Missing") -> str:
    return empty if amount is None else f"{amount:,.1f}"
