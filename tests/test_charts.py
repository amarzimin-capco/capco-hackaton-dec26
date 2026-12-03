import unittest

from reporting_poc.charts import exposure_chart, gap_chart, loan_chart, scope_chart
from reporting_poc.mapping import map_loans
from reporting_poc.reporting import build_reporting_view
from reporting_poc.synthetic_data import load_demo_data


class ChartTests(unittest.TestCase):
    def test_chart_values_reconcile_for_all_selections_and_scenarios(self):
        financial, emissions = load_demo_data()
        loans = map_loans(financial, emissions)
        selections = (None, *dict.fromkeys(loan.manufacturing_subsector for loan in loans))
        for subsector in selections:
            for simulate in (False, True):
                with self.subTest(subsector=subsector, simulate=simulate):
                    view = build_reporting_view(loans, financial, emissions, subsector, simulate=simulate)
                    exposure = exposure_chart(view)["data"]["values"]
                    self.assertEqual(sum(row["Exposure"] for row in exposure), view.total.gross_exposure_gbp)
                    self.assertEqual(sum(row["Exposure"] for row in exposure if row["Status"] == "Covered"),
                                     view.total.covered_exposure_gbp)
                    scopes = scope_chart(view)["data"]["values"]
                    self.assertEqual(sum(row["Emissions"] for row in scopes),
                                     view.total.financed_emissions.total_tco2e)
                    gaps = gap_chart(view)["data"]["values"]
                    self.assertEqual(sum(row["Exposure"] for row in gaps), view.total.gross_exposure_gbp)
                    chart = loan_chart(view, True)
                    scope_loans = chart["data"]["values"]
                    self.assertEqual(len(scope_loans), view.total.complete_loan_count)
                    self.assertEqual(sum(row["Emissions"] for row in scope_loans),
                                     view.total.financed_emissions.total_tco2e)
                    values = {row["Loan"]: row["Emissions"] for row in scope_loans}
                    order = chart["encoding"]["y"]["sort"]
                    self.assertEqual([values[loan] for loan in order], sorted(values.values(), reverse=True))
                    self.assertEqual(loan_chart(view, False)["encoding"]["y"]["sort"], sorted(values))
