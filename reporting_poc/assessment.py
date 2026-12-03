"""Compare independently defined fields with the original CSVs."""

from dataclasses import dataclass

from reporting_poc.legacy_model import SourceTable
from reporting_poc.reporting import ExposureSummary
from reporting_poc.target_model import TargetCatalogue, TargetField


@dataclass(frozen=True)
class FieldAssessment:
    target: TargetField
    action: str
    column_present: bool | None
    populated_loan_count: int | None
    total_loan_count: int
    missing_loan_ids: tuple[str, ...]
    recommendation: str
    computable: bool | None = None


def assess_target(
    catalogue: TargetCatalogue, financial: SourceTable, emissions: SourceTable, summary: ExposureSummary | None = None
) -> tuple[FieldAssessment, ...]:
    loan_ids = set(financial.by_loan_id())
    sources = {source.filename: source for source in (financial, emissions)}
    rows = []
    for target in catalogue.fields:
        if target.mapping_type == "Derive":
            computable = None
            if summary is not None and target.grain == "portfolio":
                computable = {
                    "covered_exposure_gbp": True,
                    "coverage_pct": summary.coverage_percent is not None,
                    "total_financed_emissions_tco2e": summary.financed_emissions.total_tco2e is not None,
                }.get(target.field)
            rows.append(FieldAssessment(
                target, "Derive", None, None, len(loan_ids), (), "Apply the reporting rule.", computable
            ))
            continue

        source = sources[target.source_file]
        if target.source_field not in source.columns:
            rows.append(FieldAssessment(
                target, "Missing", False, None, len(loan_ids), (), "Supply the required source column."
            ))
            continue

        populated = {
            row["loan_id"].strip()
            for row in source.rows
            if row[target.source_field].strip() != "" and row["loan_id"].strip() in loan_ids
        }
        missing = tuple(sorted(loan_ids - populated))
        actions = []
        if missing:
            actions.append(f"Request missing source data for {', '.join(missing)}.")
        if target.mapping_type == "Review":
            actions.append("Have the reporting owner review the evidence and calculation method.")
        if not actions:
            actions.append({"Reuse": "Reuse the source value.", "Transform": "Apply the listed mapping."}[target.mapping_type])
        rows.append(FieldAssessment(
            target, target.mapping_type, True, len(populated), len(loan_ids), missing, " ".join(actions)
        ))
    return tuple(rows)


@dataclass(frozen=True)
class AutomationOpportunity:
    process: str
    manual_challenge: str
    approach: str
    status: str
    dependency: str


AUTOMATION_OPPORTUNITIES = (
    AutomationOpportunity(
        "Schema and key validation", "Find missing columns, duplicate keys and invalid values by hand.",
        "Validate each source before joining and report exact errors.", "Implemented", "Correct errors at source."
    ),
    AutomationOpportunity(
        "Code mapping and unit conversion", "Compare legacy codes and mixed emissions units.",
        "Translate Manufacturing sub-sector codes and convert kgCO2e to tCO2e.",
        "Implemented", "Production needs an approved industry and asset-class mapping."
    ),
    AutomationOpportunity(
        "Data integration", "Match the two spreadsheets loan by loan.", "Left join on the validated loan ID.",
        "Implemented", "Data owners maintain shared loan identifiers."
    ),
    AutomationOpportunity(
        "Gap detection and coverage", "Look for blanks and measure how much exposure is affected.",
        "Test all three scopes and quantify missing records and covered exposure.", "Implemented",
        "New evidence comes from the data owner or provider."
    ),
    AutomationOpportunity(
        "Aggregation and reconciliation", "Rebuild totals and reconcile spreadsheets manually.",
        "Aggregate both extracts from the shared model and reconcile to the financial extract.",
        "Implemented", "Reporting team reviews the results."
    ),
    AutomationOpportunity(
        "Source-to-report traceability", "Find the inputs behind each total.",
        "Show contributing loans and original source record IDs.", "Implemented",
        "Source systems retain stable record IDs."
    ),
    AutomationOpportunity(
        "Missing emissions", "Obtain missing financed-emissions inputs.",
        "Route the gap to the responsible data owner and collect a complete record.", "Proposed",
        "External data and financed-emissions calculations."
    ),
    AutomationOpportunity(
        "Evidence and methodology", "Assess verification status and how emissions were calculated.",
        "Record evidence and route the method and disclosures for review.", "Proposed",
        "Human methodology approval, evidence review and sign-off."
    ),
)
