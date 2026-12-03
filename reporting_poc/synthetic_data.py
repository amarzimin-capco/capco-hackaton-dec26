"""Load the original Meridian Bank UK CSVs from the repository."""

import csv
from pathlib import Path

from reporting_poc.legacy_model import EMISSIONS_FILE, LOANS_FILE, SourceTable
from reporting_poc.validation import SourceValidationError

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def _load_source(path: Path) -> SourceTable:
    try:
        with path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source, strict=True)
            columns = tuple(reader.fieldnames or ())
            if len(set(columns)) != len(columns):
                raise SourceValidationError(path.name, "columns", "duplicate column headers")
            rows = []
            for row in reader:
                if None in row or None in row.values():
                    raise SourceValidationError(
                        path.name, "columns", f"wrong number of values on CSV line {reader.line_num}"
                    )
                rows.append(row)
    except (OSError, UnicodeError, csv.Error) as error:
        raise SourceValidationError(path.name, "file", str(error)) from error
    return SourceTable(path.name, columns, tuple(rows))


def load_financial(data_dir: Path = DATA_DIR) -> SourceTable:
    return _load_source(data_dir / LOANS_FILE)


def load_emissions(data_dir: Path = DATA_DIR) -> SourceTable:
    return _load_source(data_dir / EMISSIONS_FILE)


def load_demo_data(data_dir: Path = DATA_DIR) -> tuple[SourceTable, SourceTable]:
    return load_financial(data_dir), load_emissions(data_dir)
