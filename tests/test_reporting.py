import unittest
from dataclasses import replace
from decimal import Decimal

from reporting_poc.legacy_model import SCOPE_COLUMNS, SourceTable
from reporting_poc.mapping import map_loans, simulate_remediation
from reporting_poc.reporting import build_reporting_view, emissions_extract, exposure_extract, summarise
from reporting_poc.standard_model import EMISSIONS_NEEDED, MISSING_RECORD_REASON
from reporting_poc.synthetic_data import DATA_DIR, load_demo_data
from reporting_poc.validation import SourceValidationError, reconcile_exposure


def revise_row(table: SourceTable, index: int, **changes: str) -> SourceTable:
    rows = list(table.rows)
    rows[index] = {**rows[index], **changes}
    return replace(table, rows=tuple(rows))


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.financial, self.emissions = load_demo_data()

    def view(self, industry=None, simulate=False):
        mapping = map_loans(self.financial, self.emissions)
        loans = simulate_remediation(mapping) if simulate else mapping
        return build_reporting_view(loans, self.financial, self.emissions, industry)

    def test_baseline_and_filter_figures(self):
        for industry, expected in (
            (None, (3, 600_000, 400_000, "66.7%", (24, 4, 72), 100, 1)),
            ("Manufacturing", (2, 300_000, 100_000, "33.3%", (18, 0, 42), 60, 1)),
            ("Retail", (1, 300_000, 300_000, "100.0%", (6, 4, 30), 40, 0)),
        ):
            with self.subTest(industry=industry):
                view = self.view(industry)
                total = view.total
                self.assertEqual((
                    total.loan_count, total.gross_exposure_gbp, total.covered_exposure_gbp,
                    f"{total.coverage_percent:.1f}%", total.financed_emissions.scopes,
                    total.financed_emissions.total_tco2e, len(view.gaps),
                ), expected)

        baseline = self.view()
        industries = exposure_extract(baseline)
        self.assertEqual([(r["industry"], r["gross_exposure_gbp"]) for r in industries], [
            ("Manufacturing", 300_000), ("Retail", 300_000)
        ])
        reconcile_exposure(self.financial, sum(row["gross_exposure_gbp"] for row in industries))

    def test_one_filtered_set_drives_both_extracts_and_trace(self):
        view = self.view("Manufacturing")
        exposure, = exposure_extract(view)
        emissions, = emissions_extract(view)
        self.assertEqual(exposure, {
            "industry": "Manufacturing", "loan_count": 2, "gross_exposure_gbp": Decimal(300_000)
        })
        self.assertEqual(emissions["gross_exposure_gbp"], exposure["gross_exposure_gbp"])
        self.assertEqual(emissions["covered_exposure_gbp"], 100_000)
        self.assertEqual(emissions["total_financed_emissions_tco2e"], 60)
        self.assertEqual([trace.financial_row["source_record_id"] for trace in view.traces],
                         ["FIN-2026-001", "FIN-2026-002"])
        self.assertEqual(view.traces[0].original_emissions_row["source_record_id"], "ESG-2026-001")
        self.assertIsNone(view.traces[1].original_emissions_row)
        gap, = view.gaps
        self.assertEqual(gap.loan_id, "LN-2026-002")
        self.assertEqual(gap.affected_exposure_gbp, 200_000)
        self.assertEqual(gap.gap_reason, MISSING_RECORD_REASON)
        self.assertEqual(gap.data_needed, EMISSIONS_NEEDED)

    def test_zero_is_supplied_and_blank_is_missing(self):
        covered, missing, _ = map_loans(self.financial, self.emissions)
        self.assertEqual(covered.financed_emissions.scope_2_tco2e, Decimal("0.0"))
        self.assertTrue(covered.is_emissions_covered)
        self.assertFalse(missing.is_emissions_covered)
        self.assertEqual(missing.financed_emissions.scopes, (None, None, None))

        incomplete = revise_row(self.emissions, 0, **{SCOPE_COLUMNS[1]: " "})
        loans = map_loans(self.financial, incomplete)
        self.assertFalse(loans[0].is_emissions_covered)
        self.assertEqual(loans[0].financed_emissions.scopes, (18, None, 42))
        self.assertEqual(loans[0].emissions_source_record_id, "ESG-2026-001")
        self.assertIn("blank scope", loans[0].gap_reason)
        self.assertEqual(summarise(loans).gross_exposure_gbp, 600_000)
        self.assertEqual(summarise(loans).covered_exposure_gbp, 300_000)

    def test_duplicate_loan_and_source_ids_in_both_sources(self):
        for field in ("loan_id", "source_record_id"):
            for table in (self.financial, self.emissions):
                with self.subTest(source=table.filename, field=field):
                    bad = revise_row(table, 1, **{field: table.rows[0][field]})
                    financial, emissions = (bad, self.emissions) if table is self.financial else (self.financial, bad)
                    with self.assertRaisesRegex(
                        SourceValidationError, f"{table.filename}.*{field}.*duplicate.*{table.rows[0][field]}"
                    ):
                        map_loans(financial, emissions)

    def test_required_columns_and_blank_keys_are_rejected(self):
        bad = replace(self.emissions, columns=tuple(c for c in self.emissions.columns if c != SCOPE_COLUMNS[0]))
        with self.assertRaisesRegex(SourceValidationError, f"missing required columns.*{SCOPE_COLUMNS[0]}"):
            map_loans(self.financial, bad)
        for field in ("loan_id", "source_record_id", "borrower_id"):
            with self.subTest(field=field):
                with self.assertRaisesRegex(SourceValidationError, f"{self.financial.filename}.*{field}.*blank"):
                    map_loans(revise_row(self.financial, 0, **{field: " "}), self.emissions)

    def test_invalid_values_are_rejected_with_context(self):
        for field, value in (("legacy_industry_code", "OTHER"), ("gross_exposure_gbp", "oops"),
                             ("gross_exposure_gbp", "-1"), ("gross_exposure_gbp", "NaN")):
            with self.subTest(field=field, value=value):
                with self.assertRaisesRegex(SourceValidationError, f"{self.financial.filename}.*{field}.*{value}"):
                    map_loans(revise_row(self.financial, 0, **{field: value}), self.emissions)
        for value in ("oops", "-1", "Infinity"):
            with self.subTest(emissions=value):
                with self.assertRaisesRegex(SourceValidationError, f"{self.emissions.filename}.*{SCOPE_COLUMNS[0]}.*{value}"):
                    map_loans(self.financial, revise_row(self.emissions, 0, **{SCOPE_COLUMNS[0]: value}))
        with self.assertRaisesRegex(SourceValidationError, "loan_id.*no matching financial loan.*ORPHAN"):
            map_loans(self.financial, revise_row(self.emissions, 0, loan_id="ORPHAN"))

    def test_simulation_preserves_original_trace_and_exposure(self):
        original = (DATA_DIR / self.emissions.filename).read_bytes()
        simulated = self.view(simulate=True)
        self.assertEqual(simulated.total.gross_exposure_gbp, 600_000)
        self.assertEqual(simulated.total.covered_exposure_gbp, 600_000)
        self.assertEqual(simulated.total.coverage_percent, 100)
        self.assertEqual(simulated.total.financed_emissions.total_tco2e, 200)
        self.assertEqual(simulated.gaps, ())
        trace = simulated.traces[1]
        self.assertEqual(trace.canonical.scenario_record_id, "SIM-2026-002")
        self.assertEqual(trace.canonical.financed_emissions.scopes, (30, 10, 60))
        self.assertIn("unverified", trace.canonical.verification_status)
        self.assertIsNone(trace.canonical.emissions_source_record_id)
        self.assertIsNone(trace.original_emissions_row)

        manufacturing = self.view("Manufacturing", simulate=True)
        self.assertEqual(manufacturing.total.covered_exposure_gbp, 300_000)
        self.assertEqual(manufacturing.total.coverage_percent, 100)
        self.assertEqual(manufacturing.total.financed_emissions.total_tco2e, 160)
        baseline = self.view()
        self.assertEqual(baseline.total.financed_emissions.total_tco2e, 100)
        self.assertEqual(len(baseline.gaps), 1)
        self.assertEqual((DATA_DIR / self.emissions.filename).read_bytes(), original)

    def test_zero_exposure_denominator_and_reconciliation(self):
        self.assertIsNone(summarise(()).coverage_percent)
        with self.assertRaisesRegex(SourceValidationError, "source total 600000 differs from reported total 400000"):
            reconcile_exposure(self.financial, Decimal(400_000))
