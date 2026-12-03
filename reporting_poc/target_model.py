"""Read the independently specified target catalogue."""

import json
from dataclasses import dataclass
from pathlib import Path

from reporting_poc.legacy_model import EMISSIONS_FILE, LOANS_FILE
from reporting_poc.rules import RULE_LABELS
from reporting_poc.synthetic_data import DATA_DIR
from reporting_poc.validation import SourceValidationError

CATALOGUE_FILE = "target_reporting_model.json"
ENTITIES = ("Borrower", "Financial exposure", "Financed emissions", "Lineage", "Reporting controls")
MAPPING_ACTIONS = ("Reuse", "Transform", "Derive", "Review", "Missing")


@dataclass(frozen=True)
class TargetField:
    field: str
    entity: str
    definition: str
    data_type: str
    unit: str
    reporting_relevance: str
    source_file: str
    source_field: str
    transformation: str
    validation: str
    mapping_type: str
    grain: str
    required_for_demo: bool
    rule_id: str | None = None

    @property
    def rule_description(self) -> str:
        return RULE_LABELS[self.rule_id] if self.rule_id else self.transformation


@dataclass(frozen=True)
class TargetCatalogue:
    title: str
    version: str
    scope: str
    disclaimer: str
    references: dict[str, str]
    fields: tuple[TargetField, ...]


def _parse_field(path: Path, entry: dict, index: int) -> TargetField:
    try:
        target = TargetField(**entry)
    except TypeError as error:
        raise SourceValidationError(path.name, "fields", f"entry {index}: {error}") from error

    for key, value in entry.items():
        if key == "required_for_demo":
            if not isinstance(value, bool):
                raise SourceValidationError(path.name, key, f"entry {index}: expected a boolean, got {value!r}")
        elif not isinstance(value, str) or not value.strip():
            raise SourceValidationError(path.name, key, f"entry {index}: expected non-blank text, got {value!r}")

    choices = {
        "entity": ENTITIES,
        "data_type": ("string", "category", "integer", "decimal", "date", "boolean"),
        "grain": ("loan", "portfolio"),
        "mapping_type": MAPPING_ACTIONS[:-1],
        "source_file": ("Derived",) if target.mapping_type == "Derive" else (LOANS_FILE, EMISSIONS_FILE),
    }
    if target.rule_id is not None and target.rule_id not in RULE_LABELS:
        raise SourceValidationError(path.name, "rule_id", f"{target.field}: unknown rule {target.rule_id!r}")
    for key, allowed in choices.items():
        if entry[key] not in allowed:
            raise SourceValidationError(path.name, key, f"{target.field}: unexpected value {entry[key]!r}")
    return target


def load_target_catalogue(path: Path = DATA_DIR / CATALOGUE_FILE) -> TargetCatalogue:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise SourceValidationError(path.name, "file", str(error)) from error

    if not isinstance(payload, dict):
        raise SourceValidationError(path.name, "file", "expected a JSON object")
    for field in ("title", "version", "scope", "disclaimer"):
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            raise SourceValidationError(path.name, field, f"expected non-blank text, got {value!r}")
    references = payload.get("references")
    if not isinstance(references, dict) or not all(
        isinstance(references.get(name), str) and references[name].startswith("https://")
        for name in ("IFRS 7", "IFRS S2")
    ):
        raise SourceValidationError(path.name, "references", "expected HTTPS links for IFRS 7 and IFRS S2")
    entries = payload.get("fields")
    if not isinstance(entries, list) or not entries:
        raise SourceValidationError(path.name, "fields", "expected a non-empty list of entries")

    fields = []
    seen = set()
    for index, entry in enumerate(entries, start=1):
        target = _parse_field(path, entry, index)
        if target.field in seen:
            raise SourceValidationError(path.name, "field", f"duplicate target field {target.field!r}")
        fields.append(target)
        seen.add(target.field)

    return TargetCatalogue(
        payload["title"], payload["version"], payload["scope"], payload["disclaimer"], references, tuple(fields)
    )
