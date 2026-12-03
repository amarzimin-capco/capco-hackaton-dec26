import json
import unittest
from collections import Counter
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory

from reporting_poc.assessment import AUTOMATION_OPPORTUNITIES, assess_target
from reporting_poc.legacy_model import SCOPE_COLUMNS
from reporting_poc.mapping import map_loans, simulate_remediation
from reporting_poc.synthetic_data import DATA_DIR, load_demo_data
from reporting_poc.target_model import CATALOGUE_FILE, load_target_catalogue
from reporting_poc.validation import SourceValidationError


class AssessmentTests(unittest.TestCase):
    def setUp(self):
        self.catalogue = load_target_catalogue()
        self.financial, self.emissions = load_demo_data()

    def test_catalogue_and_loan_level_completeness(self):
        rows = assess_target(self.catalogue, self.financial, self.emissions)
        self.assertEqual(len(rows), 24)
        self.assertEqual(Counter(row.action for row in rows), {
            "Reuse": 8, "Transform": 9, "Derive": 5, "Review": 2
        })
        self.assertEqual(sum(row.column_present is True for row in rows), 19)
        incomplete = [row for row in rows if row.missing_loan_ids]
        self.assertEqual(len(incomplete), 9)
        self.assertTrue(all(row.populated_loan_count == 2 and row.total_loan_count == 3 for row in incomplete))
        self.assertEqual({row.missing_loan_ids for row in incomplete}, {("LN-2026-002",)})
        scope_2 = next(row for row in incomplete if row.target.field == "scope_2_tco2e")
        self.assertEqual(scope_2.action, "Transform")
        self.assertIn("LN-2026-002", scope_2.recommendation)
        for row in rows:
            if row.action == "Review":
                self.assertIn("review the evidence", row.recommendation)

    def test_assessment_distinguishes_missing_columns_from_incomplete_records(self):
        reduced = replace(self.emissions, columns=tuple(c for c in self.emissions.columns if c != SCOPE_COLUMNS[0]))
        rows = {row.target.field: row for row in assess_target(self.catalogue, self.financial, reduced)}
        self.assertEqual(rows["scope_1_tco2e"].action, "Missing")
        self.assertFalse(rows["scope_1_tco2e"].column_present)
        self.assertIsNone(rows["scope_1_tco2e"].populated_loan_count)
        self.assertTrue(rows["scope_2_tco2e"].column_present)
        self.assertEqual(rows["scope_2_tco2e"].populated_loan_count, 2)
        self.assertIsNone(rows["coverage_pct"].column_present)
        self.assertIsNone(rows["coverage_pct"].populated_loan_count)

    def test_assessment_counts_distinct_financial_loan_ids(self):
        repeated = replace(self.emissions, rows=self.emissions.rows + self.emissions.rows[:1])
        rows = assess_target(self.catalogue, self.financial, repeated)
        scope_1 = next(row for row in rows if row.target.field == "scope_1_tco2e")
        self.assertEqual(scope_1.populated_loan_count, 2)

    def test_catalogue_rejects_duplicate_fields_and_invalid_mapping_types(self):
        payload = json.loads((DATA_DIR / CATALOGUE_FILE).read_text())
        with TemporaryDirectory() as directory:
            path = Path(directory) / CATALOGUE_FILE
            fields = payload["fields"]
            path.write_text(json.dumps({**payload, "fields": fields + fields[:1]}))
            with self.assertRaisesRegex(SourceValidationError, "duplicate target field"):
                load_target_catalogue(path)
            fields[0]["mapping_type"] = "Unknown"
            path.write_text(json.dumps(payload))
            with self.assertRaisesRegex(SourceValidationError, "mapping_type.*Unknown"):
                load_target_catalogue(path)

    def test_simulation_leaves_original_assessment_and_files_intact(self):
        paths = [DATA_DIR / table.filename for table in (self.financial, self.emissions)]
        files = [path.read_bytes() for path in paths]
        before = assess_target(self.catalogue, self.financial, self.emissions)
        baseline = map_loans(self.financial, self.emissions)
        simulated = simulate_remediation(baseline)
        self.assertFalse(baseline[1].is_emissions_covered)
        self.assertTrue(simulated[1].is_emissions_covered)
        self.assertEqual(assess_target(self.catalogue, self.financial, self.emissions), before)
        self.assertEqual([path.read_bytes() for path in paths], files)

    def test_automation_distinguishes_implemented_and_proposed_work(self):
        implemented = {item.process for item in AUTOMATION_OPPORTUNITIES if item.status == "Implemented"}
        proposed = {item.process: item.dependency for item in AUTOMATION_OPPORTUNITIES if item.status == "Proposed"}
        self.assertIn("Schema and key validation", implemented)
        self.assertIn("Source-to-report traceability", implemented)
        self.assertIn("External data", proposed["Missing emissions"])
        self.assertIn("Human methodology approval", proposed["Evidence and methodology"])
