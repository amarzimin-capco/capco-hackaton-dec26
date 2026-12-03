import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from reporting_poc.synthetic_data import DATA_DIR, load_demo_data

APP_PATH = Path(__file__).resolve().parents[1] / "reporting_poc" / "app.py"


class AppTests(unittest.TestCase):
    def start_app(self):
        app = AppTest.from_file(APP_PATH, default_timeout=30).run()
        self.assertFalse(app.exception)
        return app

    def metrics(self, app):
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        return tuple(metric.value for metric in app.tabs[3].metric)

    def test_journey_and_mapping_filters(self):
        app = self.start_app()
        self.assertEqual([tab.label for tab in app.tabs],
                         ["Legacy data", "Ideal data model", "Gap & automation", "Reporting"])
        self.assertEqual(app.tabs[0].dataframe[1].value.shape, (3, 13))
        self.assertEqual(app.tabs[0].dataframe[4].value.shape, (2, 12))
        self.assertEqual(len(app.tabs[1].dataframe[0].value), 24)
        app.selectbox(key="target_entity").select("Borrower").run()
        self.assertEqual(len(app.tabs[1].dataframe[0].value), 3)
        self.assertEqual(set(app.tabs[1].dataframe[0].value["Entity"]), {"Borrower"})

        app.checkbox(key="missing_records").check().run()
        mapping = app.tabs[2].dataframe[0].value
        self.assertEqual(len(mapping), 9)
        self.assertEqual(set(mapping["Loans with a value"]), {"2/3"})
        self.assertEqual(set(mapping["Structural availability"]), {"Column present"})
        app.selectbox(key="mapping_action").select("Review").run()
        checks = app.tabs[2].dataframe[0].value
        self.assertEqual(list(checks["Target field"]), ["verification_status", "calculation_method"])
        self.assertTrue(all("review the evidence" in value for value in checks["Recommended action"]))

    def test_reporting_filters_trace_simulation_and_reset(self):
        app = self.start_app()
        files = [DATA_DIR / table.filename for table in load_demo_data()]
        original = [file.read_bytes() for file in files]
        baseline_assessment = app.tabs[2].dataframe[0].value
        self.assertEqual(self.metrics(app), ("£600,000", "£400,000", "66.7%", "100.0"))

        app.selectbox(key="report_industry").select("Manufacturing").run()
        self.assertEqual(self.metrics(app), ("£300,000", "£100,000", "33.3%", "60.0"))
        report_tables = app.tabs[3].dataframe
        self.assertEqual(report_tables[0].value["Loan count"].tolist(), [2])
        self.assertEqual(report_tables[1].value["Scope 2 (tCO₂e)"].tolist(), ["0.0"])
        self.assertEqual(report_tables[2].value["Affected exposure"].tolist(), ["£200,000"])
        self.assertEqual(report_tables[3].value["Financial source ID"].tolist(),
                         ["FIN-2026-001", "FIN-2026-002"])

        app.selectbox(key="report_industry").select("Retail").run()
        self.assertEqual(self.metrics(app), ("£300,000", "£300,000", "100.0%", "40.0"))
        self.assertIn("all three scope inputs", app.tabs[3].success[0].value)
        app.selectbox(key="report_industry").select("All").run()
        app.toggle(key="simulate_remediation").set_value(True).run()
        self.assertEqual(self.metrics(app), ("£600,000", "£600,000", "100.0%", "200.0"))

        app.selectbox(key="trace_loan").select("LN-2026-002").run()
        self.assertIn("No matching original emissions record.", [item.value for item in app.tabs[3].info])
        trace = app.tabs[3].dataframe[-1].value.set_index("Field")["Value"]
        self.assertEqual(trace["Hypothetical record ID"], "SIM-2026-002")
        self.assertEqual(trace["Original emissions ID"], "Missing")
        self.assertEqual(trace["Verification"], "Simulated, unverified")
        self.assertTrue(baseline_assessment.equals(app.tabs[2].dataframe[0].value))
        self.assertEqual([file.read_bytes() for file in files], original)

        app.selectbox(key="report_industry").select("Manufacturing").run()
        self.assertEqual(self.metrics(app), ("£300,000", "£300,000", "100.0%", "160.0"))
        app.button(key="reset_simulation").click().run()
        self.assertFalse(app.toggle(key="simulate_remediation").value)
        self.assertEqual(self.metrics(app), ("£300,000", "£100,000", "33.3%", "60.0"))

    def test_source_error_prevents_report_rendering(self):
        financial, emissions = load_demo_data()
        duplicate = replace(financial, rows=financial.rows + financial.rows[:1])
        with patch("reporting_poc.synthetic_data.load_demo_data", return_value=(duplicate, emissions)):
            app = self.start_app()
        self.assertEqual(len(app.error), 1)
        self.assertIn("ifrs_legacy_financials.csv", app.error[0].value)
        self.assertIn("duplicate IDs: LN-2026-001", app.error[0].value)
        self.assertEqual(len(app.tabs), 0)
        self.assertEqual(len(app.metric), 0)

    def test_no_covered_loans_render_without_imputing_emissions(self):
        financial, emissions = load_demo_data()
        with patch("reporting_poc.synthetic_data.load_demo_data", return_value=(financial, replace(emissions, rows=()))):
            app = self.start_app()
        self.assertEqual(self.metrics(app), ("£600,000", "£0", "0.0%", "Missing"))
