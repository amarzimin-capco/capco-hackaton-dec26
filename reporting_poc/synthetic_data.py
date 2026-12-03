"""Load the bundled synthetic 2026 loan and emissions extracts."""

import csv
from dataclasses import fields
from decimal import Decimal, InvalidOperation
from pathlib import Path

from reporting_poc.legacy_model import LegacyEmissions, LegacyLoan

LOANS_FILE = "legacy_loans.csv"
EMISSIONS_FILE = "legacy_emissions.csv"
DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _read_rows(path: Path, model: type) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as source:
        reader = csv.DictReader(source)
        expected = {field.name for field in fields(model)}
        if set(reader.fieldnames or ()) != expected:
            raise ValueError(f"{path.name} must have these columns: {', '.join(sorted(expected))}")

        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path.name}, line {reader.line_num}, has an incorrect column count")
            rows.append({column: value.strip() for column, value in row.items()})
    return rows


def _amount(value: str, location: str) -> Decimal:
    try:
        amount = Decimal(value)
    except InvalidOperation as error:
        raise ValueError(f"{location} must contain a number") from error
    if not amount.is_finite() or amount < 0:
        raise ValueError(f"{location} must contain a finite, non-negative amount")
    return amount


def _optional_amount(value: str, location: str) -> Decimal | None:
    if value != "":
        return _amount(value, location)
    return None


def load_demo_data(data_dir: Path = DATA_DIR) -> tuple[list[LegacyLoan], list[LegacyEmissions]]:
    loans = [
        LegacyLoan(
            row["facility_no"],
            row["sector_cd"],
            _amount(row["drawn_gbp"], f"{LOANS_FILE}/{row['facility_no']} drawn_gbp"),
        )
        for row in _read_rows(data_dir / LOANS_FILE, LegacyLoan)
    ]
    emissions = []
    for row in _read_rows(data_dir / EMISSIONS_FILE, LegacyEmissions):
        loan_ref = row["loan_ref"]
        scope_amounts = {
            column: _optional_amount(row[column], f"{EMISSIONS_FILE}/{loan_ref} {column}")
            for column in ("scope_1_tco2e", "scope_2_tco2e", "scope_3_tco2e")
        }
        emissions.append(LegacyEmissions(loan_ref=loan_ref, **scope_amounts))
    return loans, emissions
