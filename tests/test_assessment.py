import json
import unittest
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from reporting_poc.assessment import AUTOMATION_OPPORTUNITIES, assess_target
from reporting_poc.legacy_model import SCOPE_COLUMNS
from reporting_poc.mapping import map_loans, simulate_remediation
from reporting_poc.reporting import summarise
from reporting_poc.rules import RULE_LABELS, SUBSECTOR_RULE, UNIT_RULE
from reporting_poc.synthetic_data import DATA_DIR, load_demo_data
from reporting_poc.target_model import CATALOGUE_FILE, load_target_catalogue
from reporting_poc.validation import SourceValidationError


class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.catalogue = load_target_catalogue()
        self.financial, self.emissions = load_demo_data()

    def rows_by_field(self, emissions=None):
        return {row.target.field: row for row in assess_target(
            self.catalogue, self.financial, self.emissions if emissions is None else emissions
        )}

    def test_catalogue_and_distinct_loan_completeness(self):
        rows = self.rows_by_field()
        self.assertEqual(len(rows), 27)
        self.assertEqual(self.catalogue.version, "1.1")
        for name, count in (("scope_1_tco2e", 11), ("scope_2_tco2e", 11), ("scope_3_tco2e", 10)):
            self.assertEqual(rows[name].populated_loan_count, count)
            self.assertEqual(rows[name].total_loan_count, 12)
            self.assertEqual(rows[name].target.rule_id, UNIT_RULE)
            self.assertEqual(rows[name].target.rule_description, RULE_LABELS[UNIT_RULE])
        self.assertEqual(rows["scope_3_tco2e"].missing_loan_ids, ("LN-2026-002", "LN-2026-007"))
        self.assertEqual(rows["manufacturing_subsector"].target.rule_id, SUBSECTOR_RULE)
        self.assertEqual(rows["maturity_date"].populated_loan_count, 12)
        self.assertEqual(rows["source_emissions_unit"].populated_loan_count, 11)
        self.assertIn("review the evidence", rows["calculation_method"].recommendation)

    def test_structural_gaps_and_derived_computability_are_distinct(self):
        reduced = replace(self.emissions, columns=tuple(c for c in self.emissions.columns if c != SCOPE_COLUMNS[0]))
        rows = self.rows_by_field(reduced)
        self.assertEqual(rows["scope_1_tco2e"].action, "Missing")
        self.assertFalse(rows["scope_1_tco2e"].column_present)
        self.assertIsNone(rows["scope_1_tco2e"].populated_loan_count)
        self.assertTrue(rows["scope_2_tco2e"].column_present)
        self.assertEqual(rows["scope_2_tco2e"].populated_loan_count, 11)
        derived = {row.target.field: row for row in assess_target(
            self.catalogue, self.financial, self.emissions, summarise(())
        )}
        self.assertIsNone(derived["coverage_pct"].populated_loan_count)
        self.assertFalse(derived["coverage_pct"].computable)
        self.assertTrue(derived["covered_exposure_gbp"].computable)
        self.assertFalse(derived["total_financed_emissions_tco2e"].computable)

    def test_assessment_counts_distinct_financial_loan_ids(self):
        repeated = replace(self.emissions, rows=self.emissions.rows + self.emissions.rows[:1])
        self.assertEqual(self.rows_by_field(repeated)["scope_1_tco2e"].populated_loan_count, 11)

    def test_catalogue_rejects_duplicate_fields_and_unknown_rules(self):
        payload = json.loads((DATA_DIR / CATALOGUE_FILE).read_text())
        with TemporaryDirectory() as directory:
            path = Path(directory) / CATALOGUE_FILE
            fields = payload["fields"]
            path.write_text(json.dumps({**payload, "fields": fields + fields[:1]}))
            with self.assertRaisesRegex(SourceValidationError, "duplicate target field"):
                load_target_catalogue(path)
            fields[0]["rule_id"] = "unknown"
            path.write_text(json.dumps(payload))
            with self.assertRaisesRegex(SourceValidationError, "rule_id.*unknown"):
                load_target_catalogue(path)

    def test_simulation_preserves_baseline_and_automation_actions(self):
        baseline = self.rows_by_field()
        loans = map_loans(self.financial, self.emissions)
        self.assertFalse(loans[1].is_emissions_covered)
        self.assertTrue(simulate_remediation(loans)[1].is_emissions_covered)
        self.assertEqual(self.rows_by_field(), baseline)
        implemented = {item.process for item in AUTOMATION_OPPORTUNITIES if item.status == "Implemented"}
        proposed = {item.process: item.dependency for item in AUTOMATION_OPPORTUNITIES if item.status == "Proposed"}
        self.assertIn("Code mapping and unit conversion", implemented)
        self.assertIn("External data", proposed["Missing emissions"])
        self.assertIn("Human methodology approval", proposed["Evidence and methodology"])
