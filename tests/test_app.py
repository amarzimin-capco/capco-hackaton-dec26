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
        self.assertFalse(app.exception, app.exception)
        return app

    def metrics(self, app):
        self.assertFalse(app.exception, app.exception)
        self.assertFalse(app.error, app.error)
        return tuple(metric.value for metric in app.tabs[3].metric)

    def table(self, tab, *columns):
        return next(table.value for table in tab.dataframe if all(name in table.value for name in columns))

    def test_journey_and_all_four_real_examples(self):
        app = self.start_app()
        self.assertEqual([tab.label for tab in app.tabs],
                         ["Legacy data", "Standardised model", "Gap & automation", "Reporting"])
        self.assertEqual(self.table(app.tabs[0], "legacy_subsector_code").shape, (12, 15))
        self.assertEqual(self.table(app.tabs[0], "emissions_unit").shape, (11, 13))
        example = app.selectbox(key="model_example")
        self.assertEqual(example.value, "LN-2026-005")
        for loan_id, expected in (
            ("LN-2026-005", ("26,000 / 5,000 / 55,000 kgCO2e", "26.0 / 5.0 / 55.0 tCO₂e")),
            ("LN-2026-001", ("18 / 0 / 42 tCO2e", "18.0 / 0.0 / 42.0 tCO₂e")),
            ("LN-2026-002", ("No matching sustainability row", "Missing / Missing / Missing tCO₂e")),
            ("LN-2026-007", ("20 / 6 / Missing tCO2e", "20.0 / 6.0 / Missing tCO₂e")),
        ):
            with self.subTest(loan=loan_id):
                app.selectbox(key="model_example").select(loan_id).run()
                self.assertFalse(app.exception, app.exception)
                visible = "\n".join(element.value for element in app.tabs[1].markdown)
                for phrase in expected:
                    self.assertIn(phrase, visible)
        self.assertEqual(len(self.table(app.tabs[1], "Target field")), 27)
        app.selectbox(key="target_entity").select("Borrower").run()
        self.assertEqual(set(self.table(app.tabs[1], "Target field")["Entity"]), {"Borrower"})

    def test_mapping_filters_distinguish_completeness_and_review(self):
        app = self.start_app()
        app.selectbox(key="assessment_entity").select("Financed emissions").run()
        app.selectbox(key="mapping_status").select("Incomplete values").run()
        table = self.table(app.tabs[2], "Target field").set_index("Target field")
        self.assertEqual(table.loc["scope_1_tco2e", "Loans with a value"], "11/12")
        self.assertEqual(table.loc["scope_3_tco2e", "Loans with a value"], "10/12")
        app.selectbox(key="mapping_action").select("Review").run()
        checks = self.table(app.tabs[2], "Target field")
        self.assertEqual(list(checks["Target field"]), ["verification_status", "calculation_method"])
        self.assertTrue(all("review the evidence" in text for text in checks["Recommended action"]))

    def test_report_filters_extracts_and_trace(self):
        app = self.start_app()
        self.assertEqual(self.metrics(app), ("£1,500,000", "£1,200,000", "80.0%", "£300,000", "10/12", "672.0"))
        self.assertEqual(len(self.table(app.tabs[3], "Coverage", "Asset class")), 5)
        for name, expected in (
            ("Industrial machinery", ("£600,000", "£400,000", "66.7%", "£200,000", "2/3", "207.0")),
            ("Metals and fabricated products", ("£350,000", "£350,000", "100.0%", "£0", "3/3", "234.0")),
            ("Automotive components", ("£300,000", "£200,000", "66.7%", "£100,000", "2/3", "132.0")),
            ("Packaging and materials", ("£250,000", "£250,000", "100.0%", "£0", "3/3", "99.0")),
        ):
            with self.subTest(subsector=name):
                app.selectbox(key="report_subsector").select(name).run()
                self.assertEqual(self.metrics(app), expected)
                self.assertEqual(len(self.table(app.tabs[3], "Coverage", "Asset class")), 2)
        app.selectbox(key="report_subsector").select("Industrial machinery").run()
        trace = self.table(app.tabs[3], "Gross exposure contribution")
        self.assertEqual(trace["Financial source ID"].tolist(), ["FIN-2026-001", "FIN-2026-002", "FIN-2026-003"])
        self.assertEqual(self.table(app.tabs[3], "Affected exposure")["Affected exposure"].tolist(), ["£200,000"])
        self.assertEqual(len(app.tabs[3].get("vega_lite_chart")), 4)

    def test_simulation_provenance_and_reset_leave_other_tabs_baseline(self):
        app = self.start_app()
        files = [DATA_DIR / table.filename for table in load_demo_data()]
        original = [file.read_bytes() for file in files]
        assessment = self.table(app.tabs[2], "Target field")
        app.toggle(key="simulate_remediation").set_value(True).run()
        self.assertEqual(self.metrics(app), ("£1,500,000", "£1,500,000", "100.0%", "£0", "12/12", "842.0"))
        self.assertIn("Simulated", self.table(app.tabs[3], "Source")["Source"].tolist())
        app.selectbox(key="trace_loan").select("LN-2026-002").run()
        self.assertIn("No matching original emissions record.", [item.value for item in app.tabs[3].info])
        app.selectbox(key="trace_loan").select("LN-2026-007").run()
        trace = [table.value for table in app.tabs[3].dataframe
                 if "Field" in table.value and "Scope 3 origin" in table.value["Field"].values][0]
        provenance = trace.set_index("Field")["Value"]
        self.assertEqual(provenance["Scope 1 origin"], "ESG-2026-007")
        self.assertEqual(provenance["Scope 2 (tCO₂e)"], "6.0")
        self.assertEqual(provenance["Scope 3 origin"], "SIM-2026-007")
        self.assertTrue(assessment.equals(self.table(app.tabs[2], "Target field")))
        self.assertEqual(len(self.table(app.tabs[2], "Gap type")), 2)
        self.assertEqual(self.table(app.tabs[0], "emissions_unit").shape, (11, 13))
        app.selectbox(key="report_subsector").select("Automotive components").run()
        self.assertEqual(self.metrics(app), ("£300,000", "£300,000", "100.0%", "£0", "3/3", "202.0"))
        app.button(key="reset_simulation").click().run()
        self.assertFalse(app.toggle(key="simulate_remediation").value)
        self.assertEqual(self.metrics(app), ("£300,000", "£200,000", "66.7%", "£100,000", "2/3", "132.0"))
        self.assertEqual([file.read_bytes() for file in files], original)

    def test_source_error_stops_reports(self):
        financial, emissions = load_demo_data()
        duplicate = replace(financial, rows=financial.rows + financial.rows[:1])
        with patch("reporting_poc.synthetic_data.load_demo_data", return_value=(duplicate, emissions)):
            app = self.start_app()
        self.assertEqual(len(app.error), 1)
        self.assertIn("duplicate IDs: LN-2026-001", app.error[0].value)
        self.assertEqual(len(app.tabs), 0)

    def test_emissions_are_unavailable_without_covered_loans(self):
        financial, emissions = load_demo_data()
        with patch("reporting_poc.synthetic_data.load_demo_data", return_value=(financial, replace(emissions, rows=()))):
            app = self.start_app()
        self.assertEqual(self.metrics(app), ("£1,500,000", "£0", "0.0%", "£1,500,000", "0/12", "Unavailable"))
        self.assertEqual(set(self.table(app.tabs[3], "Total (tCO₂e)")["Total (tCO₂e)"]), {"Unavailable"})
