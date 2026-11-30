"""Nassau Candy Distributor — Product Line Profitability & Margin Performance Dashboard."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.charts import (
    build_cost_vs_sales_scatter,
    build_division_imbalance_chart,
    build_division_margin_distribution,
    build_factory_map,
    build_monthly_volatility_chart,
    build_pareto_chart,
    build_product_margin_bar,
    build_product_profit_bar,
    build_state_exposure_chart,
    build_unit_economics_bar,
)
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

st.set_page_config(
    page_title="Nassau Candy | Product Profitability & Margin Analytics",
    page_icon="🍬",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2rem;
    }
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #E6DDD2;
        border-radius: 10px;
        padding: 0.85rem 1rem;
        box-shadow: 0 1px 3px rgba(30, 27, 24, 0.04);
    }
    .insight-callout {
        background-color: #FFFFFF;
        border-left: 4px solid #7B2D26;
        padding: 0.85rem 1rem;
        border-radius: 6px;
        border-top: 1px solid #EAE3DA;
        border-right: 1px solid #EAE3DA;
        border-bottom: 1px solid #EAE3DA;
        margin-bottom: 0.75rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def get_dataset(standardize_labels: bool) -> tuple[pd.DataFrame, dict]:
    """Load and cache the cleaned Nassau Candy dataset."""
    return load_and_clean_data(standardize_labels=standardize_labels)


def _format_currency_cols(df: pd.DataFrame, currency_cols: list[str], pct_cols: list[str]) -> pd.DataFrame:
    """Return a display-formatted copy of a summary DataFrame."""
    disp = df.copy()
    for col in currency_cols:
        if col in disp.columns:
            disp[col] = disp[col].map(lambda v: f"${v:,.2f}")
    for col in pct_cols:
        if col in disp.columns:
            disp[col] = disp[col].map(lambda v: f"{v:.2f}%")
    return disp


def main() -> None:
    """Render the interactive Nassau Candy profitability & margin analytics application."""
    st.title("Nassau Candy Distributor — Product Line Profitability & Margin Analytics")
    st.caption(
        "Operational profitability, division efficiency, cost structure diagnostics, and Pareto concentration intelligence "
        "| Company reference: [nassaucandy.com](https://www.nassaucandy.com/)"
    )

    with st.sidebar:
        st.header("Analytics Filters")
        standardize_labels = st.checkbox(
            "Standardize product & division labels",
            value=True,
            help=(
                "Aligns 'OTH-FIZ-56000' (Fizzy Lifting Drinks) from raw 'Sugar' to 'Other' per SKU ID & "
                "factory table, and normalizes 'Wonka Bar - Scrumdiddlyumptious' hyphen spacing."
            ),
        )
        raw_df, audit = get_dataset(standardize_labels=standardize_labels)

        min_dt = raw_df["Order Date"].min().date()
        max_dt = raw_df["Order Date"].max().date()
        date_range = st.date_input(
            "Order Date Range",
            value=(min_dt, max_dt),
            min_value=min_dt,
            max_value=max_dt,
        )

        all_divisions = sorted(raw_df["Division"].unique().tolist())
        selected_divisions = st.multiselect(
            "Product Divisions",
            options=all_divisions,
            default=all_divisions,
        )

        all_regions = sorted(raw_df["Region"].unique().tolist())
        selected_regions = st.multiselect(
            "Customer Regions",
            options=all_regions,
            default=all_regions,
        )

        margin_threshold = st.slider(
            "Margin Risk Threshold (%)",
            min_value=0,
            max_value=85,
            value=50,
            step=1,
            help="Products with Gross Margin (%) below this threshold are flagged as Margin Risk.",
        )

        product_search = st.text_input(
            "Product Search",
            placeholder="Search by Product Name or ID...",
        ).strip()

        st.divider()
        st.caption(
            f"Dataset: {audit['rows_clean']:,} valid order lines "
            f"({audit['order_date_min']} to {audit['order_date_max']})"
        )

    # Apply sidebar filters cleanly.
    if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
        start_dt, end_dt = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    else:
        start_dt = end_dt = pd.Timestamp(date_range[0] if isinstance(date_range, (tuple, list)) else date_range)

    mask = (
        (raw_df["Order Date"] >= start_dt)
        & (raw_df["Order Date"] <= end_dt)
        & (raw_df["Division"].isin(selected_divisions))
        & (raw_df["Region"].isin(selected_regions))
    )
    if product_search:
        q = product_search.lower()
        mask &= (
            raw_df["Product Name"].str.lower().str.contains(q, na=False)
            | raw_df["Product ID"].str.lower().str.contains(q, na=False)
        )

    filtered_df = raw_df.loc[mask].copy()

    if filtered_df.empty:
        st.warning("No order records match the current filter combination. Widen your date, division, or search filters.")
        return

    kpis = compute_headline_kpis(filtered_df, margin_threshold=float(margin_threshold))
    prod_df = compute_product_summary(filtered_df, margin_threshold=float(margin_threshold))
    div_df = compute_division_summary(filtered_df)
    fac_df = compute_factory_summary(filtered_df)
    overall_monthly, div_monthly = compute_monthly_trends(filtered_df)
    pareto_profit_df = compute_pareto_table(prod_df, "Gross_Profit")
    pareto_rev_df = compute_pareto_table(prod_df, "Sales")
    region_df, state_df = compute_geography_summary(filtered_df)

    # Top KPI Strip
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Sales", f"${kpis['total_sales']:,.2f}", f"{kpis['total_orders']:,} SKU-orders")
    c2.metric("Total Gross Profit", f"${kpis['total_profit']:,.2f}", f"{kpis['blended_margin_pct']:.2f}% blended margin")
    c3.metric("Profit per Unit", f"${kpis['avg_profit_per_unit']:.2f}", f"{kpis['total_units']:,} total units")
    c4.metric(
        "Monthly Margin Volatility",
        f"{kpis['monthly_margin_volatility_pp']:.2f} pp",
        "Std dev of monthly margin",
    )
    c5.metric(
        f"SKUs Below {margin_threshold}% Margin",
        f"{kpis['products_below_threshold']} / {kpis['active_products']}",
        f"{kpis['pareto_profit_sku_count']} SKUs = 80%+ profit",
        delta_color="inverse" if kpis["products_below_threshold"] > 0 else "normal",
    )

    tab1, tab2, tab3, tab4 = st.tabs(
        [
            "Product Profitability Overview",
            "Division & Factory Performance",
            "Cost vs Margin Diagnostics",
            "Profit Concentration (Pareto) & Risk",
        ]
    )

    # ------------------------------------------------------------------
    # MODULE 1: Product Profitability Overview
    # ------------------------------------------------------------------
    with tab1:
        col_left, col_right = st.columns(2)
        with col_left:
            st.plotly_chart(build_product_profit_bar(prod_df), width="stretch")
        with col_right:
            st.plotly_chart(build_product_margin_bar(prod_df, float(margin_threshold)), width="stretch")

        st.subheader("Product-Level Profitability & Margin Leaderboard")
        display_prod = prod_df[
            [
                "Profit_Rank",
                "Margin_Rank",
                "Product ID",
                "Product Name",
                "Division",
                "Factory",
                "Units",
                "Sales",
                "Cost",
                "Gross_Profit",
                "Gross_Margin_Pct",
                "Profit_Per_Unit",
                "Revenue_Share_Pct",
                "Profit_Share_Pct",
                "Portfolio_Segment",
                "Recommended_Action",
            ]
        ].rename(
            columns={
                "Profit_Rank": "Profit Rank",
                "Margin_Rank": "Margin Rank",
                "Gross_Profit": "Gross Profit",
                "Gross_Margin_Pct": "Gross Margin (%)",
                "Profit_Per_Unit": "Profit / Unit",
                "Revenue_Share_Pct": "Rev Share (%)",
                "Profit_Share_Pct": "Profit Share (%)",
                "Portfolio_Segment": "Portfolio Segment",
                "Recommended_Action": "Action",
            }
        )
        st.dataframe(
            _format_currency_cols(
                display_prod,
                ["Sales", "Cost", "Gross Profit", "Profit / Unit"],
                ["Gross Margin (%)", "Rev Share (%)", "Profit Share (%)"],
            ),
            hide_index=True,
            width="stretch",
        )

        st.download_button(
            "Download Product Leaderboard (CSV)",
            data=prod_df.to_csv(index=False).encode("utf-8"),
            file_name="nassau_product_profitability.csv",
            mime="text/csv",
        )

        st.markdown(
            """
            <div class="insight-callout">
            <strong>Key Portfolio Pattern:</strong> Unit price and unit cost per SKU remain constant across all transactions, meaning
            individual SKU margins have <code>0.00 pp</code> internal volatility. Portfolio margin fluctuations stem entirely from
            <b>product mix shifts</b>—most notably between core Chocolate bars (64.9%–71.3% margin), high-margin Sugar gems
            like <em>Everlasting Gobstopper</em> (80.0%) and <em>Hair Toffee</em> (77.8%), and the severe margin drag of <em>Kazookles</em> (7.69%).
            </div>
            """,
            unsafe_allow_html=True,
        )

    # ------------------------------------------------------------------
    # MODULE 2: Division & Factory Performance Dashboard
    # ------------------------------------------------------------------
    with tab2:
        col_d1, col_d2 = st.columns(2)
        with col_d1:
            st.plotly_chart(build_division_imbalance_chart(div_df), width="stretch")
        with col_d2:
            st.plotly_chart(build_division_margin_distribution(prod_df), width="stretch")

        st.subheader("Division Financial Efficiency & Structural Imbalance")
        disp_div = div_df[
            [
                "Division",
                "Products",
                "Orders",
                "Units",
                "Sales",
                "Cost",
                "Gross_Profit",
                "Gross_Margin_Pct",
                "Mean_Line_Margin_Pct",
                "Monthly_Margin_Volatility_pp",
                "Revenue_Share_Pct",
                "Profit_Share_Pct",
                "Rev_Profit_Gap_pp",
            ]
        ].rename(
            columns={
                "Gross_Profit": "Gross Profit",
                "Gross_Margin_Pct": "Blended Margin (%)",
                "Mean_Line_Margin_Pct": "Mean Order Margin (%)",
                "Monthly_Margin_Volatility_pp": "Monthly Volatility (pp)",
                "Revenue_Share_Pct": "Rev Share (%)",
                "Profit_Share_Pct": "Profit Share (%)",
                "Rev_Profit_Gap_pp": "Profit-Rev Gap (pp)",
            }
        )
        disp_div["Profit-Rev Gap (pp)"] = disp_div["Profit-Rev Gap (pp)"].map(lambda v: f"{v:+.2f} pp")
        disp_div["Monthly Volatility (pp)"] = disp_div["Monthly Volatility (pp)"].map(lambda v: f"{v:.2f} pp")
        st.dataframe(
            _format_currency_cols(
                disp_div,
                ["Sales", "Cost", "Gross Profit"],
                ["Blended Margin (%)", "Mean Order Margin (%)", "Rev Share (%)", "Profit Share (%)"],
            ),
            hide_index=True,
            width="stretch",
        )

        st.plotly_chart(build_monthly_volatility_chart(overall_monthly, div_monthly), width="stretch")

        st.subheader("Manufacturing Footprint & Factory Margin Efficiency")
        col_f1, col_f2 = st.columns([1.15, 1.0])
        with col_f1:
            st.plotly_chart(build_factory_map(fac_df), width="stretch")
        with col_f2:
            disp_fac = fac_df[
                [
                    "Factory",
                    "Products",
                    "Units",
                    "Sales",
                    "Cost",
                    "Gross_Profit",
                    "Gross_Margin_Pct",
                    "Revenue_Share_Pct",
                    "Profit_Share_Pct",
                ]
            ].rename(
                columns={
                    "Gross_Profit": "Gross Profit",
                    "Gross_Margin_Pct": "Gross Margin (%)",
                    "Revenue_Share_Pct": "Rev Share (%)",
                    "Profit_Share_Pct": "Profit Share (%)",
                }
            )
            st.dataframe(
                _format_currency_cols(
                    disp_fac,
                    ["Sales", "Cost", "Gross Profit"],
                    ["Gross Margin (%)", "Rev Share (%)", "Profit Share (%)"],
                ),
                hide_index=True,
                width="stretch",
            )
            st.caption(
                "Note: Lot's O' Nuts and Wicked Choccy's represent 100% of Chocolate production and drive ~95% of total profit, "
                "while The Other Factory suffers severe blended margin compression due to Kazookles."
            )

    # ------------------------------------------------------------------
    # MODULE 3: Cost vs Margin Diagnostics & Simulator
    # ------------------------------------------------------------------
    with tab3:
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            st.plotly_chart(
                build_cost_vs_sales_scatter(prod_df, float(margin_threshold)),
                width="stretch",
            )
        with col_c2:
            st.plotly_chart(build_unit_economics_bar(prod_df), width="stretch")

        st.subheader(f"Margin Risk Flags & Portfolio Action Matrix (Threshold = {margin_threshold}%)")
        flagged_df = prod_df[
            prod_df["Below_Threshold"] | (prod_df["Portfolio_Segment"] != "Core Profit Engine")
        ][
            [
                "Product Name",
                "Division",
                "Factory",
                "Units",
                "Unit_Price_Avg",
                "Unit_Cost_Avg",
                "Profit_Per_Unit",
                "Sales",
                "Cost",
                "Gross_Profit",
                "Gross_Margin_Pct",
                "Cost_To_Sales_Pct",
                "Portfolio_Segment",
                "Recommended_Action",
            ]
        ].rename(
            columns={
                "Unit_Price_Avg": "Unit Price",
                "Unit_Cost_Avg": "Unit Cost",
                "Profit_Per_Unit": "Profit / Unit",
                "Gross_Profit": "Gross Profit",
                "Gross_Margin_Pct": "Gross Margin (%)",
                "Cost_To_Sales_Pct": "Cost Ratio (%)",
                "Portfolio_Segment": "Risk / Segment",
                "Recommended_Action": "Recommended Action",
            }
        )
        st.dataframe(
            _format_currency_cols(
                flagged_df,
                ["Unit Price", "Unit Cost", "Profit / Unit", "Sales", "Cost", "Gross Profit"],
                ["Gross Margin (%)", "Cost Ratio (%)"],
            ),
            hide_index=True,
            width="stretch",
        )

        st.subheader("Interactive Repricing & Cost Renegotiation Simulator")
        sim_cols = st.columns([1.4, 1.0, 1.0, 1.0])
        default_idx = 0
        if "Kazookles" in prod_df["Product Name"].values:
            default_idx = int(prod_df.index[prod_df["Product Name"] == "Kazookles"][0])
        with sim_cols[0]:
            target_sku = st.selectbox("Select Target Product", options=prod_df["Product Name"].tolist(), index=default_idx)
        sku_row = prod_df.loc[prod_df["Product Name"] == target_sku].iloc[0]
        with sim_cols[1]:
            new_price = st.number_input(
                "Target Unit Price ($)",
                min_value=0.10,
                max_value=100.0,
                value=float(round(sku_row["Unit_Price_Avg"], 2)),
                step=0.25,
            )
        with sim_cols[2]:
            new_cost = st.number_input(
                "Target Unit Cost ($)",
                min_value=0.05,
                max_value=100.0,
                value=float(round(sku_row["Unit_Cost_Avg"], 2)),
                step=0.10,
            )
        with sim_cols[3]:
            vol_retention = st.slider("Volume Retention (%)", min_value=50, max_value=150, value=100, step=5)

        sim = simulate_sku_adjustment(prod_df, target_sku, new_price, new_cost, float(vol_retention))
        if sim:
            s1, s2, s3, s4 = st.columns(4)
            s1.metric(
                "Simulated SKU Margin",
                f"{sim['simulated_margin_pct']:.2f}%",
                f"{sim['simulated_margin_pct'] - sim['current_margin_pct']:+.2f} pp vs current",
            )
            s2.metric(
                "Simulated SKU Profit",
                f"${sim['simulated_profit']:,.2f}",
                f"${sim['profit_delta']:+,.2f} profit delta",
            )
            s3.metric(
                "Simulated SKU Sales",
                f"${sim['simulated_sales']:,.2f}",
                f"{sim['simulated_units']:,.0f} units",
            )
            s4.metric(
                "Portfolio Margin Impact",
                f"{sim['portfolio_margin_after_pct']:.2f}%",
                f"{sim['portfolio_margin_after_pct'] - sim['portfolio_margin_before_pct']:+.2f} pp blended",
            )

    # ------------------------------------------------------------------
    # MODULE 4: Profit Concentration (Pareto) & Geographic Exposure
    # ------------------------------------------------------------------
    with tab4:
        d1, d2, d3, d4 = st.columns(4)
        d1.metric(
            "SKUs for >=80% Profit",
            f"{kpis['pareto_profit_sku_count']} of {kpis['active_products']}",
            f"{kpis['pareto_profit_sku_pct']:.1f}% of catalog",
        )
        d2.metric(
            "SKUs for >=80% Revenue",
            f"{kpis['pareto_rev_sku_count']} of {kpis['active_products']}",
            f"{kpis['pareto_rev_sku_pct']:.1f}% of catalog",
        )
        d3.metric(
            "Product Profit HHI",
            f"{kpis['product_profit_hhi']:,.0f}",
            "Moderate (>1,500)" if kpis["product_profit_hhi"] > 1500 else "Diversified",
        )
        d4.metric(
            "Division Profit HHI",
            f"{kpis['division_profit_hhi']:,.0f}",
            "Extreme (>2,500)" if kpis["division_profit_hhi"] > 2500 else "Balanced",
        )

        col_p1, col_p2 = st.columns(2)
        with col_p1:
            st.plotly_chart(build_pareto_chart(pareto_profit_df, "Gross_Profit", "Gross Profit"), width="stretch")
        with col_p2:
            st.plotly_chart(build_pareto_chart(pareto_rev_df, "Sales", "Revenue"), width="stretch")

        st.subheader("Regional Concentration & High-Density State Exposure")
        col_g1, col_g2 = st.columns([1.25, 1.0])
        with col_g1:
            st.plotly_chart(build_state_exposure_chart(state_df, top_n=15), width="stretch")
        with col_g2:
            st.markdown("**Regional Profitability Summary**")
            disp_reg = region_df[
                ["Region", "Orders", "Units", "Sales", "Gross_Profit", "Gross_Margin_Pct", "Profit_Share_Pct"]
            ].rename(
                columns={
                    "Gross_Profit": "Gross Profit",
                    "Gross_Margin_Pct": "Margin (%)",
                    "Profit_Share_Pct": "Profit Share (%)",
                }
            )
            st.dataframe(
                _format_currency_cols(disp_reg, ["Sales", "Gross Profit"], ["Margin (%)", "Profit Share (%)"]),
                hide_index=True,
                width="stretch",
            )

            st.markdown("**Lowest-Margin States/Provinces (Low-Margin SKU Mix Exposure)**")
            low_states = (
                state_df.sort_values("Gross_Margin_Pct", ascending=True)
                .head(8)[["State/Province", "Region", "Orders", "Sales", "Gross_Margin_Pct", "Low_Margin_Mix_Pct"]]
                .rename(
                    columns={
                        "Gross_Margin_Pct": "Margin (%)",
                        "Low_Margin_Mix_Pct": "<55% Margin SKU Share",
                    }
                )
            )
            st.dataframe(
                _format_currency_cols(low_states, ["Sales"], ["Margin (%)", "<55% Margin SKU Share"]),
                hide_index=True,
                width="stretch",
            )

    # ------------------------------------------------------------------
    # Data Cleaning & Validation Audit Expander
    # ------------------------------------------------------------------
    with st.expander("Data Cleaning, Validation & Audit Trail"):
        a1, a2, a3, a4 = st.columns(4)
        a1.metric("Raw Rows -> Clean Rows", f"{audit['rows_raw']:,} -> {audit['rows_clean']:,}")
        a2.metric("Profit Identity Mismatches", f"{audit['profit_identity_mismatches']}")
        a3.metric("4-Digit US ZIPs Zero-Padded", f"{audit['us_4digit_zip_padded']:,}")
        a4.metric("OTH-FIZ-56000 Division Fixes", f"{audit['division_mismatch_oth_fiz_rows']:,}")
        st.markdown(
            f"""
            - **Financial Validation**: `Sales - Cost = Gross Profit` verified across all `{audit['rows_clean']:,}` records
              (max rounding residual `{audit['max_profit_identity_diff']:.2e}`). Zero missing or non-positive Sales/Cost/Units records found.
            - **Label Standardization**: Fixed `{audit['spacing_labels_standardized']:,}` occurrences of `'Wonka Bar -Scrumdiddlyumptious'`
              and flagged `{audit['division_mismatch_oth_fiz_rows']:,}` records of `OTH-FIZ-56000` (*Fizzy Lifting Drinks*) where raw CSV
              listed Division as `Sugar` despite its `OTH-` Product ID prefix and `Other` classification in the official product-factory table.
            - **Postal Code Hygiene**: Restored leading zeroes on `{audit['us_4digit_zip_padded']:,}` East Coast US 4-digit ZIPs while preserving
              200 Canadian 3-character postal FSAs.
            - **Date Horizon Observation**: `Order Date` spans `{audit['order_date_min']}` to `{audit['order_date_max']}`, whereas `Ship Date`
              spans `{audit['ship_date_min']}` to `{audit['ship_date_max']}` (`{audit['ship_lead_days_min']}`–`{audit['ship_lead_days_max']}` days forward shift
              from synthetic dataset construction). All temporal profitability metrics anchor on `Order Date`.
            """
        )


if __name__ == "__main__":
    main()
