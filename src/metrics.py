"""Core financial KPIs, aggregations, Pareto concentration, and risk diagnostics."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd


def _safe_div(numerator: float | pd.Series, denominator: float | pd.Series, scale: float = 1.0) -> Any:
    """Safely divide scalars or Series, returning 0.0 where denominator is zero."""
    if isinstance(denominator, pd.Series):
        denom = denominator.replace(0, np.nan)
        return (numerator / denom * scale).fillna(0.0)
    if denominator == 0 or pd.isna(denominator):
        if isinstance(numerator, pd.Series):
            return pd.Series(0.0, index=numerator.index)
        return 0.0
    result = numerator / denominator * scale
    return result if isinstance(result, pd.Series) else float(result)


def _monthly_volatility_by_group(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    """Calculate monthly blended margin volatility (std dev in pp) per group."""
    if df.empty:
        return pd.DataFrame(columns=group_cols + ["Active_Months", "Monthly_Margin_Volatility_pp"])

    monthly = (
        df.groupby(group_cols + ["Order Month"], as_index=False)
        .agg(Sales=("Sales", "sum"), Gross_Profit=("Gross Profit", "sum"))
    )
    monthly["Monthly_Margin_Pct"] = _safe_div(monthly["Gross_Profit"], monthly["Sales"], 100.0)
    vol = (
        monthly.groupby(group_cols, as_index=False)
        .agg(
            Active_Months=("Order Month", "nunique"),
            Monthly_Margin_Volatility_pp=("Monthly_Margin_Pct", lambda s: float(s.std(ddof=1)) if len(s) > 1 else 0.0),
        )
    )
    return vol


def _aggregate_group(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    """Shared aggregation helper for product, division, factory, and geo tables."""
    if df.empty:
        return pd.DataFrame()

    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Gross Profit"].sum())
    total_orders = max(int(df["Order ID"].nunique()), 1)

    agg = (
        df.groupby(group_cols, as_index=False)
        .agg(
            Products=("Product ID", "nunique"),
            Orders=("Order ID", "nunique"),
            Line_Items=("Row ID", "count"),
            Units=("Units", "sum"),
            Sales=("Sales", "sum"),
            Cost=("Cost", "sum"),
            Gross_Profit=("Gross Profit", "sum"),
            Mean_Line_Margin_Pct=("Gross Margin (%)", "mean"),
        )
    )

    agg["Gross_Margin_Pct"] = _safe_div(agg["Gross_Profit"], agg["Sales"], 100.0)
    agg["Cost_To_Sales_Pct"] = _safe_div(agg["Cost"], agg["Sales"], 100.0)
    agg["Profit_Per_Unit"] = _safe_div(agg["Gross_Profit"], agg["Units"], 1.0)
    agg["Unit_Price_Avg"] = _safe_div(agg["Sales"], agg["Units"], 1.0)
    agg["Unit_Cost_Avg"] = _safe_div(agg["Cost"], agg["Units"], 1.0)
    agg["Revenue_Share_Pct"] = _safe_div(agg["Sales"], total_sales, 100.0)
    agg["Profit_Share_Pct"] = _safe_div(agg["Gross_Profit"], total_profit, 100.0)
    agg["Order_Share_Pct"] = _safe_div(agg["Orders"], total_orders, 100.0)
    agg["Rev_Profit_Gap_pp"] = agg["Profit_Share_Pct"] - agg["Revenue_Share_Pct"]

    vol = _monthly_volatility_by_group(df, group_cols)
    agg = agg.merge(vol, on=group_cols, how="left")
    agg["Monthly_Margin_Volatility_pp"] = agg["Monthly_Margin_Volatility_pp"].fillna(0.0)
    return agg


def _compute_hhi(shares_pct: pd.Series) -> float:
    """Compute Herfindahl-Hirschman Index on a 0 to 10,000 scale."""
    if shares_pct.empty:
        return 0.0
    return float((shares_pct ** 2).sum())


def _classify_product_segment(row: pd.Series, margin_threshold: float, sales_median: float) -> tuple[str, str]:
    """Assign portfolio classification and strategic action for each product."""
    margin = float(row["Gross_Margin_Pct"])
    sales = float(row["Sales"])
    rev_share = float(row["Revenue_Share_Pct"])

    if margin < margin_threshold:
        if sales >= max(sales_median, 500.0):
            return "Cost-Heavy Margin Risk", "Reprice / Renegotiate Cost"
        return "Low-Margin Tail Risk", "Discontinuation / Reprice Review"

    if rev_share >= 3.0:
        return "Core Profit Engine", "Scale & Protect Margin"
    if margin >= 70.0:
        return "High-Margin Niche Gem", "Targeted Promotion / Upsell"
    return "Low-Volume Steady SKU", "Bundle or Rationalize Review"


def compute_product_summary(df: pd.DataFrame, margin_threshold: float = 50.0) -> pd.DataFrame:
    """Compute product-level profitability metrics, rankings, and risk classifications."""
    group_cols = ["Product ID", "Product Name", "Division", "Factory"]
    prod = _aggregate_group(df, group_cols)
    if prod.empty:
        return prod

    prod["Profit_Rank"] = prod["Gross_Profit"].rank(ascending=False, method="min").astype(int)
    prod["Margin_Rank"] = prod["Gross_Margin_Pct"].rank(ascending=False, method="min").astype(int)
    prod["Sales_Rank"] = prod["Sales"].rank(ascending=False, method="min").astype(int)
    prod["Below_Threshold"] = prod["Gross_Margin_Pct"] < margin_threshold

    sales_median = float(prod["Sales"].median())
    classifications = prod.apply(
        lambda r: _classify_product_segment(r, margin_threshold, sales_median), axis=1
    )
    prod["Portfolio_Segment"] = [c[0] for c in classifications]
    prod["Recommended_Action"] = [c[1] for c in classifications]

    return prod.sort_values("Gross_Profit", ascending=False).reset_index(drop=True)


def compute_division_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compute division-level profitability, margin distribution, and imbalance metrics."""
    div = _aggregate_group(df, ["Division"])
    if div.empty:
        return div
    return div.sort_values("Gross_Profit", ascending=False).reset_index(drop=True)


def compute_factory_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Compute factory-level financial efficiency and coordinate metadata."""
    fac = _aggregate_group(df, ["Factory", "Factory Lat", "Factory Lon"])
    if fac.empty:
        return fac
    return fac.sort_values("Gross_Profit", ascending=False).reset_index(drop=True)


def compute_pareto_table(product_df: pd.DataFrame, metric_col: str) -> pd.DataFrame:
    """Build ranked Pareto concentration table for Sales or Gross Profit."""
    if product_df.empty:
        return pd.DataFrame()

    total = float(product_df[metric_col].sum())
    pareto = (
        product_df[["Product ID", "Product Name", "Division", "Factory", "Sales", "Gross_Profit", "Gross_Margin_Pct"]]
        .sort_values(metric_col, ascending=False)
        .reset_index(drop=True)
    )
    pareto["Rank"] = np.arange(1, len(pareto) + 1)
    pareto["SKU_Pct"] = (pareto["Rank"] / len(pareto)) * 100.0
    pareto["Share_Pct"] = _safe_div(pareto[metric_col], total, 100.0)
    pareto["Cumulative_Share_Pct"] = pareto["Share_Pct"].cumsum()

    # Flag the minimum prefix of products required to reach >= 80% of total value.
    prev_cum = pareto["Cumulative_Share_Pct"].shift(1, fill_value=0.0)
    pareto["In_Top_80_Band"] = prev_cum < 80.0
    return pareto


def compute_monthly_trends(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return monthly portfolio trends and monthly division margin trends."""
    if df.empty:
        return pd.DataFrame(), pd.DataFrame()

    overall = (
        df.groupby("Order Month", as_index=False)
        .agg(
            Orders=("Order ID", "nunique"),
            Units=("Units", "sum"),
            Sales=("Sales", "sum"),
            Cost=("Cost", "sum"),
            Gross_Profit=("Gross Profit", "sum"),
        )
        .sort_values("Order Month")
        .reset_index(drop=True)
    )
    overall["Gross_Margin_Pct"] = _safe_div(overall["Gross_Profit"], overall["Sales"], 100.0)

    by_div = (
        df.groupby(["Order Month", "Division"], as_index=False)
        .agg(
            Orders=("Order ID", "nunique"),
            Units=("Units", "sum"),
            Sales=("Sales", "sum"),
            Cost=("Cost", "sum"),
            Gross_Profit=("Gross Profit", "sum"),
        )
        .sort_values(["Order Month", "Division"])
        .reset_index(drop=True)
    )
    by_div["Gross_Margin_Pct"] = _safe_div(by_div["Gross_Profit"], by_div["Sales"], 100.0)
    return overall, by_div


def compute_geography_summary(df: pd.DataFrame, low_margin_cutoff: float = 55.0) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Compute Region and State/Province performance with low-margin mix exposure."""
    if df.empty:
        return pd.DataFrame(), pd.DataFrame()

    region_df = _aggregate_group(df, ["Region"]).sort_values("Sales", ascending=False).reset_index(drop=True)
    state_df = _aggregate_group(df, ["Country/Region", "Region", "State/Province"])

    low_margin_sales = (
        df.assign(
            Low_Margin_Sales=np.where(df["Gross Margin (%)"] < low_margin_cutoff, df["Sales"], 0.0)
        )
        .groupby(["Country/Region", "Region", "State/Province"], as_index=False)["Low_Margin_Sales"]
        .sum()
    )
    state_df = state_df.merge(low_margin_sales, on=["Country/Region", "Region", "State/Province"], how="left")
    state_df["Low_Margin_Mix_Pct"] = _safe_div(state_df["Low_Margin_Sales"], state_df["Sales"], 100.0)
    state_df = state_df.sort_values("Sales", ascending=False).reset_index(drop=True)
    return region_df, state_df


def compute_headline_kpis(df: pd.DataFrame, margin_threshold: float = 50.0) -> dict[str, Any]:
    """Compute top-level KPI summary dictionary for the active dataset slice."""
    if df.empty:
        return {
            "total_sales": 0.0,
            "total_cost": 0.0,
            "total_profit": 0.0,
            "total_units": 0,
            "total_orders": 0,
            "total_base_orders": 0,
            "total_lines": 0,
            "total_customers": 0,
            "active_products": 0,
            "blended_margin_pct": 0.0,
            "avg_profit_per_unit": 0.0,
            "monthly_margin_volatility_pp": 0.0,
            "products_below_threshold": 0,
            "pareto_rev_sku_count": 0,
            "pareto_rev_sku_pct": 0.0,
            "pareto_profit_sku_count": 0,
            "pareto_profit_sku_pct": 0.0,
            "product_profit_hhi": 0.0,
            "division_profit_hhi": 0.0,
            "factory_profit_hhi": 0.0,
        }

    total_sales = float(df["Sales"].sum())
    total_cost = float(df["Cost"].sum())
    total_profit = float(df["Gross Profit"].sum())
    total_units = int(df["Units"].sum())

    prod = compute_product_summary(df, margin_threshold=margin_threshold)
    div = compute_division_summary(df)
    fac = compute_factory_summary(df)
    overall_monthly, _ = compute_monthly_trends(df)

    pareto_rev = compute_pareto_table(prod, "Sales")
    pareto_prof = compute_pareto_table(prod, "Gross_Profit")

    rev_80_count = int(pareto_rev["In_Top_80_Band"].sum()) if not pareto_rev.empty else 0
    prof_80_count = int(pareto_prof["In_Top_80_Band"].sum()) if not pareto_prof.empty else 0
    n_prod = max(len(prod), 1)

    vol_pp = (
        float(overall_monthly["Gross_Margin_Pct"].std(ddof=1))
        if len(overall_monthly) > 1
        else 0.0
    )

    return {
        "total_sales": total_sales,
        "total_cost": total_cost,
        "total_profit": total_profit,
        "total_units": total_units,
        "total_orders": int(df["Order ID"].nunique()),
        "total_base_orders": int(df["Base Order ID"].nunique()),
        "total_lines": len(df),
        "total_customers": int(df["Customer ID"].nunique()),
        "active_products": len(prod),
        "blended_margin_pct": _safe_div(total_profit, total_sales, 100.0),
        "avg_profit_per_unit": _safe_div(total_profit, total_units, 1.0),
        "monthly_margin_volatility_pp": vol_pp,
        "products_below_threshold": int(prod["Below_Threshold"].sum()) if not prod.empty else 0,
        "pareto_rev_sku_count": rev_80_count,
        "pareto_rev_sku_pct": (rev_80_count / n_prod) * 100.0,
        "pareto_profit_sku_count": prof_80_count,
        "pareto_profit_sku_pct": (prof_80_count / n_prod) * 100.0,
        "product_profit_hhi": _compute_hhi(prod["Profit_Share_Pct"]),
        "division_profit_hhi": _compute_hhi(div["Profit_Share_Pct"]),
        "factory_profit_hhi": _compute_hhi(fac["Profit_Share_Pct"]),
    }


def simulate_sku_adjustment(
    product_df: pd.DataFrame,
    product_name: str,
    new_unit_price: float,
    new_unit_cost: float,
    volume_retention_pct: float = 100.0,
) -> dict[str, float]:
    """Estimate financial impact of repricing or cost renegotiation on a target SKU."""
    row = product_df.loc[product_df["Product Name"] == product_name]
    if row.empty:
        return {}

    r = row.iloc[0]
    curr_units = float(r["Units"])
    curr_sales = float(r["Sales"])
    curr_profit = float(r["Gross_Profit"])
    curr_margin = float(r["Gross_Margin_Pct"])

    sim_units = curr_units * (volume_retention_pct / 100.0)
    sim_sales = sim_units * new_unit_price
    sim_cost = sim_units * new_unit_cost
    sim_profit = sim_sales - sim_cost
    sim_margin = _safe_div(sim_profit, sim_sales, 100.0)

    port_sales = float(product_df["Sales"].sum())
    port_profit = float(product_df["Gross_Profit"].sum())
    new_port_sales = port_sales - curr_sales + sim_sales
    new_port_profit = port_profit - curr_profit + sim_profit

    return {
        "current_sales": curr_sales,
        "current_profit": curr_profit,
        "current_margin_pct": curr_margin,
        "simulated_units": sim_units,
        "simulated_sales": sim_sales,
        "simulated_cost": sim_cost,
        "simulated_profit": sim_profit,
        "simulated_margin_pct": sim_margin,
        "profit_delta": sim_profit - curr_profit,
        "portfolio_margin_before_pct": _safe_div(port_profit, port_sales, 100.0),
        "portfolio_margin_after_pct": _safe_div(new_port_profit, new_port_sales, 100.0),
    }
