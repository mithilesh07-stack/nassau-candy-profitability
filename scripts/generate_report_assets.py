"""Generate verified summary statistics and publication-grade PNG figures for reports."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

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

FIG_DIR = Path(__file__).resolve().parent.parent / "reports" / "figures"

DIV_COLORS = {
    "Chocolate": "#5C2C1D",
    "Other": "#2A6F7B",
    "Sugar": "#D4882A",
}


def _configure_matplotlib() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": "#FFFFFF",
            "axes.facecolor": "#FCFBF9",
            "axes.edgecolor": "#D5CBBF",
            "axes.grid": True,
            "grid.color": "#EAE3DA",
            "grid.linestyle": "--",
            "grid.alpha": 0.7,
            "font.size": 10,
            "axes.titlesize": 12,
            "axes.titleweight": "bold",
        }
    )


def plot_product_profit_and_margin(prod_df: pd.DataFrame, out_path: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6.2), sharey=False)

    p_prof = prod_df.sort_values("Gross_Profit", ascending=True)
    colors1 = [DIV_COLORS[d] for d in p_prof["Division"]]
    ax1.barh(p_prof["Product Name"], p_prof["Gross_Profit"], color=colors1)
    ax1.set_title("A. Total Gross Profit by SKU ($)")
    ax1.set_xlabel("Gross Profit ($)")
    for i, (_, r) in enumerate(p_prof.iterrows()):
        ax1.text(r["Gross_Profit"] + 250, i, f"${r['Gross_Profit']:,.0f}", va="center", fontsize=8.5)
    ax1.set_xlim(0, p_prof["Gross_Profit"].max() * 1.18)

    p_marg = prod_df.sort_values("Gross_Margin_Pct", ascending=True)
    colors2 = ["#C0392B" if m < 50.0 else "#2E7D5B" for m in p_marg["Gross_Margin_Pct"]]
    ax2.barh(p_marg["Product Name"], p_marg["Gross_Margin_Pct"], color=colors2)
    ax2.axvline(50.0, color="#1E1B18", linestyle="--", linewidth=1.2, label="50% Risk Threshold")
    ax2.set_title("B. Gross Margin (%) Leaderboard")
    ax2.set_xlabel("Gross Margin (%)")
    for i, (_, r) in enumerate(p_marg.iterrows()):
        ax2.text(r["Gross_Margin_Pct"] + 1.0, i, f"{r['Gross_Margin_Pct']:.1f}%", va="center", fontsize=8.5)
    ax2.set_xlim(0, 92)
    ax2.legend(loc="lower right")

    fig.suptitle("Nassau Candy Product-Level Profit Scale vs Margin Efficiency (2024–2025)", fontsize=13.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_division_and_factory(div_df: pd.DataFrame, fac_df: pd.DataFrame, out_path: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2))

    x = np.arange(len(div_df))
    w = 0.36
    ax1.bar(x - w / 2, div_df["Revenue_Share_Pct"], width=w, label="Revenue Share (%)", color="#C89B7B")
    ax1.bar(x + w / 2, div_df["Profit_Share_Pct"], width=w, label="Profit Share (%)", color="#5C2C1D")
    ax1.set_xticks(x)
    ax1.set_xticklabels(div_df["Division"])
    ax1.set_ylabel("Share of Portfolio (%)")
    ax1.set_ylim(0, 108)
    ax1.set_title("A. Division Revenue vs Profit Imbalance")
    ax1.legend()
    for i, (_, r) in enumerate(div_df.iterrows()):
        ax1.text(i - w / 2, r["Revenue_Share_Pct"] + 1.5, f"{r['Revenue_Share_Pct']:.1f}%", ha="center", fontsize=8.5)
        ax1.text(i + w / 2, r["Profit_Share_Pct"] + 1.5, f"{r['Profit_Share_Pct']:.1f}%", ha="center", fontsize=8.5)

    f_ord = fac_df.sort_values("Gross_Margin_Pct", ascending=True)
    f_colors = ["#C0392B" if m < 50 else "#2E7D5B" for m in f_ord["Gross_Margin_Pct"]]
    ax2.barh(f_ord["Factory"], f_ord["Gross_Margin_Pct"], color=f_colors)
    ax2.set_xlim(0, 108)
    ax2.set_xlabel("Blended Gross Margin (%)")
    ax2.set_title("B. Factory Blended Margin & Profit Share")
    for i, (_, r) in enumerate(f_ord.iterrows()):
        ax2.text(
            r["Gross_Margin_Pct"] + 1.2,
            i,
            f"{r['Gross_Margin_Pct']:.1f}% (${r['Gross_Profit']:,.0f} | {r['Profit_Share_Pct']:.1f}%)",
            va="center",
            fontsize=8.5,
        )

    fig.suptitle("Division & Manufacturing Factory Financial Performance", fontsize=13.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_cost_vs_sales_and_pareto(prod_df: pd.DataFrame, pareto_prof: pd.DataFrame, out_path: Path) -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14.5, 5.6))

    for div_name, sub in prod_df.groupby("Division"):
        ax1.scatter(
            sub["Sales"],
            sub["Cost"],
            s=np.clip(sub["Units"] * 0.065, 45, 420),
            color=DIV_COLORS[div_name],
            alpha=0.82,
            edgecolors="#1E1B18",
            linewidth=0.8,
            label=div_name,
        )
    max_x = prod_df["Sales"].max() * 1.15
    xs = np.linspace(0, max_x, 100)
    ax1.plot(xs, xs, linestyle=":", color="#C0392B", label="0% Break-Even")
    ax1.plot(xs, xs * 0.5, linestyle="--", color="#1E1B18", label="50% Margin Isoline")
    label_offsets = {
        "Kazookles": (8, 6),
        "Lickable Wallpaper": (8, -10),
        "Wonka Bar - Triple Dazzle Caramel": (-120, 16),
        "Wonka Bar - Scrumdiddlyumptious": (-120, -18),
    }
    for _, r in prod_df.iterrows():
        name = r["Product Name"]
        if name in label_offsets:
            dx, dy = label_offsets[name]
            ax1.annotate(name, (r["Sales"], r["Cost"]), xytext=(dx, dy), textcoords="offset points", fontsize=8)
    ax1.set_xlim(-800, max_x)
    ax1.set_title("A. Cost vs Sales Diagnostics (Bubble = Units)")
    ax1.set_xlabel("Total Sales ($)")
    ax1.set_ylabel("Total Cost ($)")
    leg = ax1.legend(loc="upper left", fontsize=8.5, markerscale=0.55)
    for handle in leg.legend_handles[:3]:
        if hasattr(handle, "set_sizes"):
            handle.set_sizes([60.0])

    bar_colors = ["#7B2D26" if b else "#CFC7BD" for b in pareto_prof["In_Top_80_Band"]]
    x_pos = np.arange(len(pareto_prof))
    ax2.bar(x_pos, pareto_prof["Gross_Profit"], color=bar_colors)
    ax2.set_xticks(x_pos)
    ax2.set_xticklabels(pareto_prof["Product Name"], rotation=45, ha="right", fontsize=8)
    ax2.set_ylabel("Gross Profit ($)")
    ax2.set_title("B. Profit Concentration (Pareto Curve)")

    ax2_r = ax2.twinx()
    ax2_r.plot(x_pos, pareto_prof["Cumulative_Share_Pct"], color="#1E1B18", marker="o", markersize=4, linewidth=2)
    ax2_r.axhline(80.0, color="#C0392B", linestyle="--", linewidth=1.2)
    ax2_r.set_ylabel("Cumulative Profit Share (%)")
    ax2_r.set_ylim(0, 108)
    ax2_r.grid(False)

    fig.suptitle("Cost Structure Diagnostics & Profit Concentration Risk", fontsize=13.5, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def plot_monthly_volatility(overall_m: pd.DataFrame, div_m: pd.DataFrame, out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(12, 4.6))
    all_months = overall_m["Order Month"].tolist()
    for div_name in ["Chocolate", "Other", "Sugar"]:
        sub = (
            div_m[div_m["Division"] == div_name]
            .set_index("Order Month")
            .reindex(all_months)
            .reset_index()
        )
        ax.plot(
            sub["Order Month"],
            sub["Gross_Margin_Pct"],
            marker="o",
            markersize=4,
            linewidth=1.8,
            color=DIV_COLORS[div_name],
            label=f"{div_name} Division",
        )
    ax.plot(
        overall_m["Order Month"],
        overall_m["Gross_Margin_Pct"],
        linestyle="--",
        linewidth=2.3,
        color="#1E1B18",
        label="Blended Portfolio",
    )
    ax.set_title("Monthly Gross Margin Volatility Across Divisions (2024–2025)")
    ax.set_ylabel("Monthly Blended Margin (%)")
    ax.set_ylim(0, 88)
    plt.xticks(rotation=40, ha="right", fontsize=8.5)
    ax.legend(loc="lower left", ncol=4)
    fig.tight_layout()
    fig.savefig(out_path, dpi=200, bbox_inches="tight")
    plt.close(fig)


def main() -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    _configure_matplotlib()

    df_std, audit = load_and_clean_data(standardize_labels=True)
    kpis = compute_headline_kpis(df_std, margin_threshold=50.0)
    prod_df = compute_product_summary(df_std, margin_threshold=50.0)
    div_df = compute_division_summary(df_std)
    fac_df = compute_factory_summary(df_std)
    pareto_prof = compute_pareto_table(prod_df, "Gross_Profit")
    pareto_rev = compute_pareto_table(prod_df, "Sales")
    overall_m, div_m = compute_monthly_trends(df_std)
    region_df, state_df = compute_geography_summary(df_std)

    plot_product_profit_and_margin(prod_df, FIG_DIR / "fig1_product_profit_margin.png")
    plot_division_and_factory(div_df, fac_df, FIG_DIR / "fig2_division_factory_performance.png")
    plot_cost_vs_sales_and_pareto(prod_df, pareto_prof, FIG_DIR / "fig3_cost_pareto_diagnostics.png")
    plot_monthly_volatility(overall_m, div_m, FIG_DIR / "fig4_monthly_margin_volatility.png")

    kaz_reprice = simulate_sku_adjustment(prod_df, "Kazookles", new_unit_price=5.00, new_unit_cost=3.00)
    kaz_costcut = simulate_sku_adjustment(prod_df, "Kazookles", new_unit_price=3.25, new_unit_cost=1.625)

    snapshot = {
        "audit": audit,
        "kpis": kpis,
        "kazookles_reprice_5_00": kaz_reprice,
        "kazookles_costcut_1_625": kaz_costcut,
        "top_5_states": state_df.head(5)[["State/Province", "Orders", "Sales", "Gross_Profit", "Gross_Margin_Pct", "Order_Share_Pct"]].to_dict(orient="records"),
        "bottom_5_states": state_df.sort_values("Gross_Margin_Pct").head(5)[["State/Province", "Region", "Sales", "Gross_Margin_Pct", "Low_Margin_Mix_Pct"]].to_dict(orient="records"),
        "pareto_profit_top5_cum": float(pareto_prof["Cumulative_Share_Pct"].iloc[4]),
        "pareto_rev_top5_cum": float(pareto_rev["Cumulative_Share_Pct"].iloc[4]),
    }
    out_json = FIG_DIR.parent / "verified_metrics.json"
    out_json.write_text(json.dumps(snapshot, indent=2), encoding="utf-8")
    print("Generated 4 figures and verified_metrics.json successfully.")


if __name__ == "__main__":
    main()
