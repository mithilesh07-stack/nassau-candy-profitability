"""Reusable Plotly visualization builders for the Nassau Candy dashboard."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

PALETTE = {
    "Chocolate": "#5C2C1D",
    "Other": "#2A6F7B",
    "Sugar": "#D4882A",
    "above_threshold": "#2E7D5B",
    "below_threshold": "#C0392B",
    "accent": "#7B2D26",
    "muted": "#8C8278",
    "grid": "#EAE3DA",
}

SEGMENT_COLORS = {
    "Core Profit Engine": "#2E7D5B",
    "High-Margin Niche Gem": "#2A6F7B",
    "Low-Volume Steady SKU": "#D4882A",
    "Low-Margin Tail Risk": "#E07A5F",
    "Cost-Heavy Margin Risk": "#C0392B",
}


def _apply_layout(fig: go.Figure, title: str, height: int = 420) -> go.Figure:
    """Apply consistent typography, margins, and subtle grid styling."""
    fig.update_layout(
        title=dict(text=title, font=dict(size=16, color="#1E1B18"), x=0.0, xanchor="left"),
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(255,255,255,0.75)",
        font=dict(family="sans-serif", color="#1E1B18", size=12),
        margin=dict(l=20, r=20, t=52, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
    )
    fig.update_xaxes(gridcolor=PALETTE["grid"], zerolinecolor=PALETTE["grid"])
    fig.update_yaxes(gridcolor=PALETTE["grid"], zerolinecolor=PALETTE["grid"])
    return fig


def build_product_profit_bar(prod_df: pd.DataFrame) -> go.Figure:
    """Horizontal bar chart ranking products by total Gross Profit."""
    ordered = prod_df.sort_values("Gross_Profit", ascending=True)
    fig = px.bar(
        ordered,
        x="Gross_Profit",
        y="Product Name",
        color="Division",
        orientation="h",
        color_discrete_map=PALETTE,
        text=ordered.apply(lambda r: f"${r['Gross_Profit']:,.0f} ({r['Profit_Share_Pct']:.1f}%)", axis=1),
        hover_data={
            "Sales": ":$,.2f",
            "Cost": ":$,.2f",
            "Gross_Margin_Pct": ":.2f",
            "Units": ":,",
            "Factory": True,
        },
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_xaxes(title="Total Gross Profit ($)", tickprefix="$")
    fig.update_yaxes(title="")
    return _apply_layout(fig, "Product Gross Profit Contribution ($ & Share %)", height=480)


def build_product_margin_bar(prod_df: pd.DataFrame, margin_threshold: float) -> go.Figure:
    """Horizontal bar chart ranking products by Gross Margin (%) against threshold."""
    ordered = prod_df.sort_values("Gross_Margin_Pct", ascending=True).copy()
    ordered["Status"] = np.where(
        ordered["Gross_Margin_Pct"] < margin_threshold,
        f"Below {margin_threshold:.0f}% Threshold",
        f"Meets >= {margin_threshold:.0f}% Threshold",
    )
    fig = px.bar(
        ordered,
        x="Gross_Margin_Pct",
        y="Product Name",
        color="Status",
        orientation="h",
        color_discrete_map={
            f"Below {margin_threshold:.0f}% Threshold": PALETTE["below_threshold"],
            f"Meets >= {margin_threshold:.0f}% Threshold": PALETTE["above_threshold"],
        },
        text=ordered["Gross_Margin_Pct"].map(lambda v: f"{v:.1f}%"),
        hover_data={
            "Division": True,
            "Profit_Per_Unit": ":$.2f",
            "Unit_Price_Avg": ":$.2f",
            "Unit_Cost_Avg": ":$.2f",
        },
    )
    fig.add_vline(
        x=margin_threshold,
        line_dash="dash",
        line_color="#1E1B18",
        annotation_text=f"Target {margin_threshold:.0f}%",
        annotation_position="top right",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_xaxes(title="Gross Margin (%)", range=[0, 95], ticksuffix="%")
    fig.update_yaxes(title="")
    return _apply_layout(fig, "Product Gross Margin (%) Leaderboard vs Target Threshold", height=480)


def build_division_imbalance_chart(div_df: pd.DataFrame) -> go.Figure:
    """Compare Revenue Share vs Profit Share across Divisions."""
    melted = div_df.melt(
        id_vars=["Division", "Gross_Margin_Pct", "Rev_Profit_Gap_pp"],
        value_vars=["Revenue_Share_Pct", "Profit_Share_Pct"],
        var_name="Metric",
        value_name="Share_Pct",
    )
    melted["Metric"] = melted["Metric"].map(
        {"Revenue_Share_Pct": "Revenue Share (%)", "Profit_Share_Pct": "Profit Share (%)"}
    )
    fig = px.bar(
        melted,
        x="Division",
        y="Share_Pct",
        color="Metric",
        barmode="group",
        color_discrete_map={"Revenue Share (%)": "#C89B7B", "Profit Share (%)": "#5C2C1D"},
        text=melted["Share_Pct"].map(lambda v: f"{v:.1f}%"),
        hover_data={"Gross_Margin_Pct": ":.2f", "Rev_Profit_Gap_pp": ":+.2f"},
    )
    fig.update_traces(textposition="outside")
    fig.update_yaxes(title="Portfolio Share (%)", range=[0, 108], ticksuffix="%")
    fig.update_xaxes(title="")
    return _apply_layout(fig, "Division Revenue vs Profit Share Imbalance", height=400)


def build_division_margin_distribution(prod_df: pd.DataFrame) -> go.Figure:
    """Show SKU-level margin spread within each Division (plus units sizing)."""
    fig = px.strip(
        prod_df,
        x="Division",
        y="Gross_Margin_Pct",
        color="Division",
        color_discrete_map=PALETTE,
        hover_name="Product Name",
        hover_data={"Sales": ":$,.2f", "Gross_Profit": ":$,.2f", "Units": ":,"},
    )
    fig.update_traces(marker=dict(size=13, line=dict(width=1, color="#1E1B18")))
    # Overlay box summary for divisions with >=2 products.
    for div_name, sub in prod_df.groupby("Division"):
        fig.add_trace(
            go.Box(
                x=sub["Division"],
                y=sub["Gross_Margin_Pct"],
                name=f"{div_name} Spread",
                marker_color=PALETTE.get(div_name, "#555555"),
                fillcolor="rgba(0,0,0,0)",
                line=dict(width=1.5),
                showlegend=False,
                hoverinfo="skip",
            )
        )
    fig.update_yaxes(title="SKU Gross Margin (%)", range=[0, 90], ticksuffix="%")
    fig.update_xaxes(title="")
    return _apply_layout(fig, "Margin Dispersion Across Divisions (Each Point = 1 SKU)", height=400)


def build_monthly_volatility_chart(overall_m: pd.DataFrame, div_m: pd.DataFrame) -> go.Figure:
    """Plot monthly blended margin trajectories to visualize mix-driven volatility."""
    fig = go.Figure()
    for div_name in sorted(div_m["Division"].unique()):
        sub = div_m[div_m["Division"] == div_name]
        fig.add_trace(
            go.Scatter(
                x=sub["Order Month"],
                y=sub["Gross_Margin_Pct"],
                mode="lines+markers",
                name=f"{div_name} Division",
                line=dict(color=PALETTE.get(div_name, "#666"), width=2),
                marker=dict(size=5),
                hovertemplate="%{x}<br>" + div_name + ": %{y:.2f}%<extra></extra>",
            )
        )
    fig.add_trace(
        go.Scatter(
            x=overall_m["Order Month"],
            y=overall_m["Gross_Margin_Pct"],
            mode="lines",
            name="Blended Portfolio",
            line=dict(color="#1E1B18", width=2.5, dash="dash"),
            hovertemplate="%{x}<br>Portfolio: %{y:.2f}%<extra></extra>",
        )
    )
    fig.update_yaxes(title="Monthly Blended Margin (%)", ticksuffix="%", range=[0, 90])
    fig.update_xaxes(title="Order Month", tickangle=-35)
    return _apply_layout(
        fig,
        "Monthly Margin Volatility by Division (Mix-Driven Fluctuations Over Time)",
        height=400,
    )


def build_factory_map(fac_df: pd.DataFrame) -> go.Figure:
    """Plot US manufacturing footprint using provided factory coordinates."""
    fig = px.scatter_geo(
        fac_df,
        lat="Factory Lat",
        lon="Factory Lon",
        size="Gross_Profit",
        color="Gross_Margin_Pct",
        hover_name="Factory",
        size_max=42,
        color_continuous_scale="RdYlGn",
        range_color=[10, 75],
        hover_data={
            "Products": True,
            "Sales": ":$,.2f",
            "Gross_Profit": ":$,.2f",
            "Profit_Share_Pct": ":.2f",
            "Factory Lat": ":.4f",
            "Factory Lon": ":.4f",
        },
        scope="usa",
    )
    fig.update_traces(
        text=fac_df["Factory"],
        mode="markers+text",
        textposition="top center",
        marker=dict(line=dict(width=1.2, color="#1E1B18")),
    )
    fig.update_layout(
        geo=dict(
            bgcolor="rgba(0,0,0,0)",
            lakecolor="#EAF2F8",
            landcolor="#F5EFE6",
            subunitcolor="#D5CBBF",
        ),
        coloraxis_colorbar=dict(title="Margin %"),
    )
    return _apply_layout(fig, "Factory Footprint: Profit Scale vs Margin Efficiency", height=430)


def build_cost_vs_sales_scatter(prod_df: pd.DataFrame, margin_threshold: float) -> go.Figure:
    """Cost vs Sales scatter with break-even and target margin reference isolines."""
    fig = px.scatter(
        prod_df,
        x="Sales",
        y="Cost",
        size="Units",
        color="Portfolio_Segment",
        color_discrete_map=SEGMENT_COLORS,
        hover_name="Product Name",
        text="Product Name",
        size_max=45,
        hover_data={
            "Division": True,
            "Factory": True,
            "Gross_Profit": ":$,.2f",
            "Gross_Margin_Pct": ":.2f",
            "Cost_To_Sales_Pct": ":.2f",
            "Recommended_Action": True,
        },
    )
    fig.update_traces(textposition="top center", textfont=dict(size=9))

    max_sales = max(float(prod_df["Sales"].max()) * 1.12, 100.0)
    x_line = np.linspace(0, max_sales, 100)
    # Break-even line (Cost = Sales -> 0% margin)
    fig.add_trace(
        go.Scatter(
            x=x_line,
            y=x_line,
            mode="lines",
            name="0% Margin (Break-Even)",
            line=dict(color="#C0392B", dash="dot", width=1.5),
            hoverinfo="skip",
        )
    )
    # User threshold line: Cost = Sales * (1 - threshold/100)
    cost_ratio = max(0.0, 1.0 - margin_threshold / 100.0)
    fig.add_trace(
        go.Scatter(
            x=x_line,
            y=x_line * cost_ratio,
            mode="lines",
            name=f"{margin_threshold:.0f}% Margin Target Line",
            line=dict(color="#1E1B18", dash="dash", width=1.8),
            hoverinfo="skip",
        )
    )

    fig.update_xaxes(title="Total Product Sales ($)", tickprefix="$", range=[0, max_sales])
    fig.update_yaxes(title="Total Manufacturing Cost ($)", tickprefix="$")
    return _apply_layout(
        fig,
        "Cost vs Sales Diagnostics (Above Target Line = Margin Risk)",
        height=480,
    )


def build_unit_economics_bar(prod_df: pd.DataFrame) -> go.Figure:
    """Stacked unit price decomposition: Unit Cost vs Profit per Unit."""
    ordered = prod_df.sort_values("Gross_Margin_Pct", ascending=True)
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=ordered["Product Name"],
            x=ordered["Unit_Cost_Avg"],
            name="Unit Cost ($)",
            orientation="h",
            marker_color="#C0392B",
            hovertemplate="%{y}<br>Unit Cost: $%{x:.2f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            y=ordered["Product Name"],
            x=ordered["Profit_Per_Unit"],
            name="Profit per Unit ($)",
            orientation="h",
            marker_color="#2E7D5B",
            hovertemplate="%{y}<br>Profit/Unit: $%{x:.2f}<extra></extra>",
        )
    )
    fig.update_layout(barmode="stack")
    fig.update_xaxes(title="Unit Price Breakdown ($ / Unit)", tickprefix="$")
    fig.update_yaxes(title="")
    return _apply_layout(fig, "Per-Unit Economics: Cost vs Profit per Unit", height=460)


def build_pareto_chart(pareto_df: pd.DataFrame, metric_col: str, metric_label: str) -> go.Figure:
    """Dual-axis Pareto chart highlighting the 80% contribution threshold."""
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    colors = [
        PALETTE["accent"] if in_80 else "#CFC7BD"
        for in_80 in pareto_df["In_Top_80_Band"]
    ]
    fig.add_trace(
        go.Bar(
            x=pareto_df["Product Name"],
            y=pareto_df[metric_col],
            name=metric_label,
            marker_color=colors,
            hovertemplate="%{x}<br>" + metric_label + ": $%{y:,.2f}<extra></extra>",
        ),
        secondary_y=False,
    )
    fig.add_trace(
        go.Scatter(
            x=pareto_df["Product Name"],
            y=pareto_df["Cumulative_Share_Pct"],
            name="Cumulative Share (%)",
            mode="lines+markers",
            line=dict(color="#1E1B18", width=2.5),
            marker=dict(size=6),
            hovertemplate="%{x}<br>Cumulative: %{y:.1f}%<extra></extra>",
        ),
        secondary_y=True,
    )
    fig.add_hline(
        y=80.0,
        line_dash="dash",
        line_color="#C0392B",
        secondary_y=True,
        annotation_text="80% Threshold",
        annotation_position="bottom right",
    )
    fig.update_xaxes(title="", tickangle=-38)
    fig.update_yaxes(title_text=f"{metric_label} ($)", tickprefix="$", secondary_y=False)
    fig.update_yaxes(title_text="Cumulative Share (%)", ticksuffix="%", range=[0, 108], secondary_y=True)
    return _apply_layout(fig, f"Pareto Concentration: {metric_label} by Ranked Product", height=440)


def build_state_exposure_chart(state_df: pd.DataFrame, top_n: int = 15) -> go.Figure:
    """Top N volume states: Order volume vs Blended Margin (%) to detect concentration."""
    top_states = state_df.head(top_n).sort_values("Orders", ascending=True)
    fig = px.bar(
        top_states,
        x="Orders",
        y="State/Province",
        color="Gross_Margin_Pct",
        orientation="h",
        color_continuous_scale="RdYlGn",
        range_color=[60, 70],
        text=top_states.apply(lambda r: f"{r['Orders']:,} orders | {r['Gross_Margin_Pct']:.1f}%", axis=1),
        hover_data={
            "Region": True,
            "Sales": ":$,.2f",
            "Gross_Profit": ":$,.2f",
            "Order_Share_Pct": ":.1f",
            "Low_Margin_Mix_Pct": ":.1f",
        },
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    fig.update_xaxes(title="Unique Orders")
    fig.update_yaxes(title="")
    fig.update_layout(coloraxis_colorbar=dict(title="Margin %"))
    return _apply_layout(
        fig,
        f"Top {top_n} High-Density States: Order Concentration vs Margin (%)",
        height=470,
    )
