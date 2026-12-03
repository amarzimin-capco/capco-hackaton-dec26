import unittest
from dataclasses import replace
from decimal import Decimal

from reporting_poc.legacy_model import SCOPE_COLUMNS, SourceTable
from reporting_poc.mapping import map_loans, simulate_remediation
from reporting_poc.reporting import build_reporting_view, emissions_extract, exposure_extract, summarise
from reporting_poc.rules import SUBSECTORS
from reporting_poc.standard_model import MISSING_RECORD, PARTIAL_SCOPE
from reporting_poc.synthetic_data import DATA_DIR, load_demo_data
from reporting_poc.validation import SourceValidationError, reconcile_exposure


def revise_row(table: SourceTable, index: int, **changes: str) -> SourceTable:
    rows = list(table.rows)
    rows[index] = {**rows[index], **changes}
    return replace(table, rows=tuple(rows))


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.financial, self.emissions = load_demo_data()
        self.loans = map_loans(self.financial, self.emissions)

    def view(self, subsector=None, simulate=False):
        return build_reporting_view(self.loans, self.financial, self.emissions, subsector, simulate=simulate)

    def assert_summary(self, total, expected):
        self.assertEqual((
            total.loan_count, total.complete_loan_count, total.gross_exposure_gbp,
            total.covered_exposure_gbp, total.uncovered_exposure_gbp,
            f"{total.coverage_percent:.1f}%", total.financed_emissions.scopes,
            total.financed_emissions.total_tco2e,
        ), expected)

    def test_all_baseline_and_filter_figures(self):
        baseline = self.view()
        self.assertEqual((len(self.financial.rows), len(self.emissions.rows), len(self.loans)), (12, 11, 12))
        self.assertEqual(sum(loan.matched_emissions_record for loan in self.loans), 11)
        self.assert_summary(baseline.total, (12, 10, 1500000, 1200000, 300000, "80.0%", (193, 46, 433), 672))
        for code, expected in {
            "MCH": (3, 2, 600000, 400000, 200000, "66.7%", (63, 12, 132), 207),
            "MET": (3, 3, 350000, 350000, 0, "100.0%", (68, 17, 149), 234),
            "AUT": (3, 2, 300000, 200000, 100000, "66.7%", (33, 10, 89), 132),
            "PKG": (3, 3, 250000, 250000, 0, "100.0%", (29, 7, 63), 99),
        }.items():
            with self.subTest(code=code):
                self.assert_summary(self.view(SUBSECTORS[code]).total, expected)
                self.assert_summary(baseline.by_subsector[SUBSECTORS[code]], expected)

    def test_filtered_extracts_charts_gaps_and_trace_reconcile(self):
        view = self.view(SUBSECTORS["MCH"])
        exposure, total = exposure_extract(view)
        emissions, total_emissions = emissions_extract(view)
        self.assertEqual(exposure["subsector"], SUBSECTORS["MCH"])
        self.assertEqual(exposure["loan_count"], 3)
        self.assertEqual(total["gross_exposure_gbp"], 600000)
        self.assertEqual(emissions["gross_exposure_gbp"], 600000)
        self.assertEqual(total_emissions["covered_exposure_gbp"], 400000)
        self.assertEqual(emissions["total_financed_emissions_tco2e"], 207)
        self.assertEqual([trace.financial_row["source_record_id"] for trace in view.traces],
                         ["FIN-2026-001", "FIN-2026-002", "FIN-2026-003"])
        self.assertIsNone(view.traces[1].original_emissions_row)
        self.assertEqual(sum(view.exposure_by_status.values()), 600000)
        self.assertEqual(sum(view.source_mix.values()), 600000)
        baseline = self.view()
        self.assertEqual(baseline.source_mix, {
            "Synthetic borrower disclosure": 780000, "Synthetic ESG provider estimate": 250000,
            "Synthetic sector proxy": 170000, "Uncovered": 300000,
        })
        self.assertEqual([(gap.loan_id, gap.gap_type, gap.affected_exposure_gbp, gap.missing_scopes)
                          for gap in baseline.gaps], [
            ("LN-2026-002", MISSING_RECORD, 200000, ("Scope 1", "Scope 2", "Scope 3")),
            ("LN-2026-007", PARTIAL_SCOPE, 100000, ("Scope 3",)),
        ])
        self.assertEqual(sum(loan.gross_exposure_gbp for loan in self.loans if loan.matched_emissions_record), 1300000)

    def test_normalisation_preserves_raw_kg_zero_and_partial_scopes(self):
        by_id = {trace.canonical.loan_id[-3:]: trace for trace in self.view().traces}
        self.assertEqual(by_id["005"].original_emissions_row[SCOPE_COLUMNS[0]], "26000")
        self.assertEqual(by_id["005"].canonical.source_emissions_unit, "kgCO2e")
        self.assertEqual(by_id["005"].canonical.financed_emissions.scopes, (26, 5, 55))
        self.assertEqual(by_id["011"].canonical.financed_emissions.scopes, (5, 1, 12))
        self.assertEqual(by_id["001"].canonical.financed_emissions.scope_2_tco2e, 0)
        self.assertTrue(by_id["001"].canonical.is_emissions_covered)
        self.assertEqual(by_id["007"].canonical.financed_emissions.scopes, (20, 6, None))
        self.assertTrue(by_id["007"].canonical.matched_emissions_record)
        self.assertFalse(by_id["007"].canonical.is_emissions_covered)
        self.assertEqual(by_id["007"].original_emissions_row[SCOPE_COLUMNS[2]], "")

    def test_duplicate_loan_and_source_ids_in_both_sources(self):
        for field in ("loan_id", "source_record_id"):
            for table in (self.financial, self.emissions):
                with self.subTest(source=table.filename, field=field):
                    bad = revise_row(table, 1, **{field: table.rows[0][field]})
                    financial, emissions = (bad, self.emissions) if table is self.financial else (self.financial, bad)
                    with self.assertRaisesRegex(SourceValidationError, f"{table.filename}.*{field}.*duplicate"):
                        map_loans(financial, emissions)

    def test_required_columns_blank_keys_and_orphans_are_rejected(self):
        bad = replace(self.emissions, columns=tuple(c for c in self.emissions.columns if c != SCOPE_COLUMNS[0]))
        with self.assertRaisesRegex(SourceValidationError, f"missing required columns.*{SCOPE_COLUMNS[0]}"):
            map_loans(self.financial, bad)
        for field in ("loan_id", "source_record_id", "borrower_id"):
            with self.subTest(field=field):
                with self.assertRaisesRegex(SourceValidationError, f"{self.financial.filename}.*{field}.*blank"):
                    map_loans(revise_row(self.financial, 0, **{field: " "}), self.emissions)
        with self.assertRaisesRegex(SourceValidationError, "loan_id.*no matching financial loan.*ORPHAN"):
            map_loans(self.financial, revise_row(self.emissions, 0, loan_id="ORPHAN"))

    def test_invalid_amounts_codes_units_and_context_are_rejected(self):
        for table, field, value in (
            (self.financial, "legacy_industry_code", "RTL"),
            (self.financial, "legacy_subsector_code", "OTHER"),
            (self.financial, "gross_exposure_gbp", "oops"),
            (self.financial, "gross_exposure_gbp", "-1"),
            (self.financial, "gross_exposure_gbp", "NaN"),
            (self.financial, "currency", "USD"),
            (self.financial, "reporting_date", "2026-12-31"),
            (self.financial, "maturity_date", "2027-02-30"),
            (self.emissions, "emissions_unit", "lbs"),
            (self.emissions, SCOPE_COLUMNS[0], "oops"),
            (self.emissions, SCOPE_COLUMNS[0], "-1"),
            (self.emissions, SCOPE_COLUMNS[0], "Infinity"),
            (self.emissions, "bank_id", "OTHER"),
            (self.emissions, "portfolio_year", "2025"),
            (self.emissions, "emissions_reporting_year", "2025"),
        ):
            with self.subTest(field=field, value=value):
                bad = revise_row(table, 0, **{field: value})
                pair = (bad, self.emissions) if table is self.financial else (self.financial, bad)
                with self.assertRaisesRegex(SourceValidationError, f"{table.filename}.*{field}.*{value}"):
                    map_loans(*pair)

    def test_simulation_fills_only_target_fields_and_keeps_original_provenance(self):
        files = [DATA_DIR / table.filename for table in (self.financial, self.emissions)]
        before = [file.read_bytes() for file in files]
        view = self.view(simulate=True)
        self.assert_summary(view.total, (12, 12, 1500000, 1500000, 0, "100.0%", (243, 62, 537), 842))
        self.assertEqual(view.gaps, ())
        self.assertEqual(view.source_mix["Simulated"], 300000)
        self.assertEqual(view.total.gross_exposure_gbp, sum(view.source_mix.values()))
        for code, total in (("MCH", 307), ("AUT", 202), ("MET", 234), ("PKG", 99)):
            self.assertEqual(self.view(SUBSECTORS[code], simulate=True).total.financed_emissions.total_tco2e, total)
        missing, partial = view.traces[1], view.traces[6]
        self.assertIsNone(missing.original_emissions_row)
        self.assertFalse(missing.canonical.matched_emissions_record)
        self.assertEqual(missing.canonical.scope_origin("Scope 1", Decimal(30)), "SIM-2026-002")
        self.assertEqual(partial.original_emissions_row[SCOPE_COLUMNS[2]], "")
        self.assertEqual(partial.canonical.financed_emissions.scopes, (20, 6, 44))
        self.assertEqual(partial.canonical.scope_origin("Scope 1", Decimal(20)), "ESG-2026-007")
        self.assertEqual(partial.canonical.scope_origin("Scope 3", Decimal(44)), "SIM-2026-007")
        self.assertEqual(self.view().total, view.baseline)
        self.assertEqual(simulate_remediation(self.loans), tuple(trace.canonical for trace in view.traces))
        self.assertEqual([file.read_bytes() for file in files], before)

    def test_uncovered_and_zero_denominator_and_reconciliation(self):
        self.assertIsNone(summarise(()).coverage_percent)
        self.assertIsNone(summarise((self.loans[1],)).financed_emissions.total_tco2e)
        self.assertEqual(summarise((self.loans[1],)).coverage_percent, 0)
        with self.assertRaisesRegex(SourceValidationError, "source total 1500000 differs"):
            reconcile_exposure(self.financial, Decimal(400000), 12)
        with self.assertRaisesRegex(SourceValidationError, "source has 12 loans but model has 11"):
            reconcile_exposure(self.financial, Decimal(1500000), 11)
