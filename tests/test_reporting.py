import unittest
from dataclasses import replace
from decimal import Decimal

from reporting_poc.gap_analysis import find_emissions_gaps
from reporting_poc.mapping import map_loans
from reporting_poc.reporting import summarise, summarise_by_industry
from reporting_poc.standard_model import FinancedEmissions, SourceRecord
from reporting_poc.synthetic_data import load_demo_data
from reporting_poc.validation import reconcile_exposure


class ReportingTests(unittest.TestCase):
    def setUp(self):
        self.loans, self.emissions = load_demo_data()

    def test_demo_figures_and_source_records(self):
        mapped = map_loans(self.loans, self.emissions)
        portfolio = summarise(mapped)
        industries = summarise_by_industry(mapped)

        self.assertEqual(industries["Manufacturing"].drawn_balance_gbp, 300_000)
        self.assertEqual(industries["Retail"].drawn_balance_gbp, 300_000)
        self.assertEqual(industries["Manufacturing"].covered_balance_gbp, 100_000)
        self.assertEqual(portfolio.drawn_balance_gbp, 600_000)
        self.assertEqual(portfolio.covered_balance_gbp, 400_000)
        self.assertEqual(f"{portfolio.coverage_percent:.1f}%", "66.7%")
        self.assertEqual(portfolio.financed_emissions, FinancedEmissions(30, 6, 9))
        reconcile_exposure(self.loans, sum(row.drawn_balance_gbp for row in industries.values()))

        self.assertEqual(mapped[0].loan_source, SourceRecord("legacy_loans.csv", "L001"))
        self.assertEqual(mapped[0].emissions_source, SourceRecord("legacy_emissions.csv", "L001"))
        gap, = find_emissions_gaps(mapped)
        self.assertEqual(gap.loan_id, "L002")
        self.assertEqual(gap.affected_exposure_gbp, 200_000)
        self.assertEqual(gap.source, SourceRecord("legacy_loans.csv", "L002"))

    def test_zero_emissions_count_as_covered(self):
        zero = replace(self.emissions[0], scope_1_tco2e=0, scope_2_tco2e=0, scope_3_tco2e=0)
        mapped = map_loans(self.loans[:1], [zero])
        portfolio = summarise(mapped)

        self.assertEqual(portfolio.financed_emissions, FinancedEmissions(0, 0, 0))
        self.assertEqual(portfolio.coverage_percent, 100)
        self.assertEqual(find_emissions_gaps(mapped), [])

    def test_incomplete_emissions_are_flagged_against_the_source_record(self):
        incomplete = replace(self.emissions[0], scope_2_tco2e=None)
        mapped = map_loans(self.loans[:1], [incomplete])

        self.assertEqual(summarise(mapped).coverage_percent, 0)
        self.assertIsNone(summarise(mapped).financed_emissions)
        gap, = find_emissions_gaps(mapped)
        self.assertEqual(gap.source, SourceRecord("legacy_emissions.csv", "L001"))

    def test_duplicate_ids_in_either_file_stop_mapping(self):
        with self.assertRaisesRegex(ValueError, "Duplicate loan ID L001 in legacy_loans.csv"):
            map_loans(self.loans + self.loans[:1], self.emissions)
        with self.assertRaisesRegex(ValueError, "Duplicate loan ID L001 in legacy_emissions.csv"):
            map_loans(self.loans, self.emissions + self.emissions[:1])

    def test_unmapped_industry_or_unmatched_emissions_stop_mapping(self):
        with self.assertRaisesRegex(ValueError, "Unknown industry code"):
            map_loans([replace(self.loans[0], sector_cd="OTHER")], [])
        with self.assertRaisesRegex(ValueError, "Emissions have no matching loan: L003"):
            map_loans(self.loans[:1], self.emissions)

    def test_reconciliation_detects_a_dropped_balance(self):
        with self.assertRaisesRegex(ValueError, "Reported exposure does not match"):
            reconcile_exposure(self.loans, Decimal(400_000))
