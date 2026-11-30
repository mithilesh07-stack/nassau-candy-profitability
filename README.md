# Nassau Candy — Product Line Profitability & Margin Performance Analysis

[![Streamlit App](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://streamlit.io)

> **Unified Mentor Internship Project** | Analytical scope: 10,194 order lines · 15 SKUs · 3 divisions · 5 factories · 2024–2025

---

## Overview

This project delivers a full data-driven profitability analysis for [Nassau Candy Distributor](https://www.nassaucandy.com/), transforming raw wholesale order data into actionable margin intelligence. The analysis identifies which products truly drive profit, which divisions underperform, and where pricing or cost renegotiation can unlock immediate returns.

**Key findings:**
- Blended gross margin: **65.91%** on **$141,783.63** total sales
- **5 of 15 SKUs** (all Chocolate Wonka Bars) drive **95.06%** of gross profit
- *Kazookles* earns only **7.69% margin** ($0.25/unit) — worst in portfolio; repricing to $5.00 adds **+$649.25 (+700%) profit**
- *Everlasting Gobstopper* (80.0%) and *Hair Toffee* (77.78%) are highest-margin but critically under-commercialized

---

## Project Structure

```
nassau-candy-profitability/
├── app.py                          # Streamlit dashboard (4 tabs)
├── data/
│   └── nassau_candy_sales.csv      # 10,194-row transactional dataset
├── src/
│   ├── data_loader.py              # Cleaning, validation, factory enrichment
│   ├── metrics.py                  # KPIs, Pareto, HHI, margin simulator
│   └── charts.py                   # 10 Plotly chart builders
├── reports/
│   ├── Nassau_Candy_Research_Paper.pdf
│   ├── Nassau_Candy_Executive_Summary.pdf
│   ├── verified_metrics.json       # All verified KPI numbers
│   └── figures/                    # 4 Matplotlib report figures
├── docs/
│   ├── research_paper.md
│   ├── executive_summary.md
│   └── video_walkthrough_script.md
├── tests/
│   └── test_analytics.py           # 7 unit tests (all passing)
├── scripts/
│   ├── generate_report_assets.py   # Generates PNG figures
│   └── generate_pdfs.py            # Generates PDF reports
└── requirements.txt
```

---

## Dashboard Tabs

| Tab | Contents |
|-----|----------|
| **Product Profitability Overview** | Margin leaderboard, profit contribution charts, segment flags |
| **Division & Factory Performance** | Revenue vs profit comparison, margin distribution, factory map |
| **Cost vs Margin Diagnostics** | Cost-sales scatter, margin risk flags, repricing simulator |
| **Pareto & Concentration Risk** | Pareto curves, HHI indices, geographic concentration |

---

## Running Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

---

## Running Tests

```bash
python -m pytest tests/ -v
```

All 7 tests pass on Python 3.14 + pandas 3.0.1 + Streamlit 1.59.1.

---

## Data Cleaning Notes

| Issue | Rows Affected | Fix Applied |
|-------|--------------|-------------|
| Wonka Bar name missing space after hyphen | 2,064 | Standardized to `Wonka Bar - Scrumdiddlyumptious` |
| Fizzy Lifting Drinks labeled `Sugar` (should be `Other`) | 6 | Corrected to `Other` per product-factory specification |
| East Coast ZIP codes missing leading zero | 449 | Zero-padded to 5-digit format |
| Ship dates 900–1,642 days ahead of order dates | All | Synthetic dataset artifact — all KPIs use Order Date |

---

## Key KPIs Computed

- **Gross Margin (%)** = Gross Profit / Sales × 100
- **Profit per Unit ($)** = Gross Profit / Units
- **Revenue Contribution (%)** = SKU Sales / Total Sales × 100
- **Profit Contribution (%)** = SKU Gross Profit / Total Gross Profit × 100
- **Margin Volatility (pp)** = Monthly std dev of blended gross margin
- **HHI** = Herfindahl-Hirschman Index (concentration; >2,500 = high)

---

## Reports

- [Research Paper (PDF)](reports/Nassau_Candy_Research_Paper.pdf)
- [Executive Summary (PDF)](reports/Nassau_Candy_Executive_Summary.pdf)

---

*Project completed as part of the Unified Mentor Data Analytics Internship — November 2026.*
