"""Automated verification tests for Nassau Candy data loading and financial metrics."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.data_loader import load_and_clean_data
from src.metrics import (
    compute_division_summary,
    compute_factory_summary,
    compute_geography_summary,
    compute_headline_kpis,
    compute_monthly_trends,
    compute_pareto_table,
    compute_product_summary,
    simulate_sku_adjustment,
)


class TestNassauCandyAnalytics(unittest.TestCase):
    """Test suite verifying cleaning, financial identity, Pareto, and simulator math."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.df_std, cls.audit_std = load_and_clean_data(standardize_labels=True)
        cls.df_raw, cls.audit_raw = load_and_clean_data(standardize_labels=False)

    def test_data_integrity_and_cleaning(self) -> None:
        self.assertEqual(self.audit_std["rows_raw"], 10194)
        self.assertEqual(self.audit_std["rows_clean"], 10194)
        self.assertEqual(self.audit_std["rows_dropped"], 0)
        self.assertEqual(self.audit_std["profit_identity_mismatches"], 0)
        self.assertEqual(self.audit_std["unmapped_factory_rows"], 0)
        self.assertEqual(self.audit_std["us_4digit_zip_padded"], 449)
        self.assertEqual(self.audit_std["spacing_labels_standardized"], 2064)
        self.assertEqual(self.audit_std["division_mismatch_oth_fiz_rows"], 6)

    def test_label_standardization_behavior(self) -> None:
        fizzy_std = self.df_std.loc[self.df_std["Product ID"] == "OTH-FIZ-56000", "Division"].unique()
        fizzy_raw = self.df_raw.loc[self.df_raw["Product ID"] == "OTH-FIZ-56000", "Division"].unique()
        self.assertEqual(fizzy_std.tolist(), ["Other"])
        self.assertEqual(fizzy_raw.tolist(), ["Sugar"])
        self.assertIn("Wonka Bar - Scrumdiddlyumptious", self.df_std["Product Name"].values)

    def test_postal_code_padding(self) -> None:
        us_codes = self.df_std.loc[self.df_std["Country/Region"] == "United States", "Postal Code"]
        ca_codes = self.df_std.loc[self.df_std["Country/Region"] == "Canada", "Postal Code"]
        self.assertTrue((us_codes.str.len() == 5).all())
        self.assertTrue((ca_codes.str.len() == 3).all())

    def test_headline_kpis_and_totals(self) -> None:
        kpis = compute_headline_kpis(self.df_std, margin_threshold=50.0)
        self.assertAlmostEqual(kpis["total_sales"], 141783.63, places=2)
        self.assertAlmostEqual(kpis["total_cost"], 48340.83, places=2)
        self.assertAlmostEqual(kpis["total_profit"], 93442.80, places=2)
        self.assertEqual(kpis["total_units"], 38654)
        self.assertEqual(kpis["active_products"], 15)
        self.assertEqual(kpis["pareto_profit_sku_count"], 5)
        self.assertEqual(kpis["pareto_rev_sku_count"], 5)
        # Kazookles (7.69%), Fun Dip (40.0%), Nerds (46.67%), SweeTARTS (46.67%) are below 50%
        self.assertEqual(kpis["products_below_threshold"], 4)

    def test_product_division_factory_sums_reconcile(self) -> None:
        prod = compute_product_summary(self.df_std, margin_threshold=50.0)
        div = compute_division_summary(self.df_std)
        fac = compute_factory_summary(self.df_std)

        self.assertAlmostEqual(prod["Gross_Profit"].sum(), 93442.80, places=2)
        self.assertAlmostEqual(div["Gross_Profit"].sum(), 93442.80, places=2)
        self.assertAlmostEqual(fac["Gross_Profit"].sum(), 93442.80, places=2)
        self.assertAlmostEqual(prod["Profit_Share_Pct"].sum(), 100.0, places=4)
        self.assertAlmostEqual(div["Revenue_Share_Pct"].sum(), 100.0, places=4)

        kaz = prod.loc[prod["Product Name"] == "Kazookles"].iloc[0]
        self.assertAlmostEqual(kaz["Gross_Margin_Pct"], 7.6923, places=3)
        self.assertEqual(kaz["Portfolio_Segment"], "Cost-Heavy Margin Risk")

    def test_pareto_and_geography(self) -> None:
        prod = compute_product_summary(self.df_std, margin_threshold=50.0)
        pareto_p = compute_pareto_table(prod, "Gross_Profit")
        self.assertAlmostEqual(pareto_p["Cumulative_Share_Pct"].iloc[-1], 100.0, places=4)
        # First 5 SKUs (all Chocolate bars) cross 80% threshold at 95.06%
        self.assertEqual(int(pareto_p["In_Top_80_Band"].sum()), 5)

        overall_m, div_m = compute_monthly_trends(self.df_std)
        self.assertEqual(len(overall_m), 24)
        self.assertFalse(div_m.empty)

        region_df, state_df = compute_geography_summary(self.df_std)
        self.assertEqual(len(region_df), 4)
        self.assertEqual(len(state_df), 59)

    def test_simulator_and_empty_frame_safety(self) -> None:
        prod = compute_product_summary(self.df_std, margin_threshold=50.0)
        sim = simulate_sku_adjustment(prod, "Kazookles", new_unit_price=5.00, new_unit_cost=3.00)
        self.assertAlmostEqual(sim["simulated_margin_pct"], 40.0, places=2)
        self.assertAlmostEqual(sim["profit_delta"], 649.25, places=2)

        empty_df = self.df_std.iloc[0:0]
        kpis_empty = compute_headline_kpis(empty_df)
        self.assertEqual(kpis_empty["total_sales"], 0.0)
        self.assertTrue(compute_product_summary(empty_df).empty)


if __name__ == "__main__":
    unittest.main(verbosity=2)
