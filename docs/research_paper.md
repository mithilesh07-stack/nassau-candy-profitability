# Product Line Profitability & Margin Performance Analysis for Nassau Candy Distributor

**Date:** November 2026  
**Company Reference:** [Nassau Candy Distributor](https://www.nassaucandy.com/)  
**Analytical Scope:** 10,194 Order Line Items | 15 Confectionery SKUs | 3 Divisions | 5 Manufacturing Facilities (2024–2025)

---

## Abstract

In wholesale confectionery distribution, gross sales volume frequently obscures true financial performance. High-velocity SKUs can quietly erode enterprise profitability when manufacturing costs absorb most of the selling price, while high-margin niche items may remain under-merchandised despite superior unit economics. Using 10,194 order records across 8,549 unique SKU-orders (5,111 base shipments and 5,044 customers) spanning January 2024 through December 2025, this study evaluates product-line profitability, division efficiency, factory concentration, cost structures, and Pareto dependency for Nassau Candy Distributor.

Across the full portfolio, Nassau Candy generated **$141,783.63** in total sales against **$48,340.83** in manufacturing cost, yielding **$93,442.80** in gross profit at a **65.91%** blended gross margin and **$2.42** average profit per unit. However, profitability is extraordinarily concentrated: **5 of 15 products (33.3% of the catalog)**—all belonging to the *Chocolate* division—account for **92.88% of revenue** and **95.06% of total gross profit** (Division Profit HHI = **9,058**). Conversely, *Kazookles* (`OTH-KAZ-38000`) generates **$1,205.75** in revenue (rank #7 overall) but delivers just **$92.75** in gross profit at a **7.69%** gross margin (**92.31%** cost-to-sales ratio). Meanwhile, *Everlasting Gobstopper* (**80.00%** margin, **$8.00**/unit profit) and *Hair Toffee* (**77.78%** margin, **$3.50**/unit profit) achieve the portfolio's highest margins yet combined for only **30 units sold** across two years. We formalize targeted repricing, cost-renegotiation, SKU rationalization, and high-margin promotional strategies—demonstrating that repricing *Kazookles* alone to a 40% margin threshold lifts its SKU gross profit by **+$649.25 (+700%)**.

---

## 1. Background & Business Context

Founded in 1920 and headquartered in Hicksville, New York, [Nassau Candy Distributor](https://www.nassaucandy.com/) is a national manufacturer and B2B wholesale distributor of bulk candy, specialty chocolates, confections, and gourmet foods operating distribution facilities across New York, Michigan, Florida, Texas, and California. Because B2B wholesale margins are sensitive to raw ingredient expenses, manufacturing overhead, and SKU-mix shifts across geographic territories, relying on top-line sales rankings leads to reactive pricing and misallocated promotional budgets.

This project addresses four core analytical gaps:
1. Identifying which product lines and factories truly drive gross margin and absolute dollar profit.
2. Detecting high-sales products that mask weak unit economics and margin risk.
3. Quantifying structural profitability imbalances and mix-driven margin volatility across divisions.
4. Measuring Pareto profit concentration and geographic/factory over-dependency risks.

---

## 2. Dataset Overview & Data Cleaning Audit

### 2.1 Schema & Enrichment
The transactional dataset contains **10,194 records** across 18 attributes (`Row ID`, `Order ID`, `Order Date`, `Ship Date`, `Ship Mode`, `Customer ID`, `Country/Region`, `City`, `State/Province`, `Postal Code`, `Division`, `Region`, `Product ID`, `Product Name`, `Sales`, `Units`, `Gross Profit`, `Cost`). Transactions cover **59 states and provinces** across the **United States (9,994 lines)** and **Canada (200 lines)** from **2024-01-02 to 2025-12-31**. Each product maps deterministically to one of five manufacturing facilities via the official product-factory correlation specification:

| Factory | Latitude | Longitude | Assigned Products |
| :--- | :---: | :---: | :--- |
| **Lot's O' Nuts** | 32.881893 | -111.768036 | Wonka Bar - Nutty Crunch Surprise, Wonka Bar - Fudge Mallows, Wonka Bar - Scrumdiddlyumptious |
| **Wicked Choccy's** | 32.076176 | -81.088371 | Wonka Bar - Milk Chocolate, Wonka Bar - Triple Dazzle Caramel |
| **Sugar Shack** | 48.119140 | -96.181150 | Laffy Taffy, SweeTARTS, Nerds, Fun Dip, Fizzy Lifting Drinks |
| **Secret Factory** | 41.446333 | -90.565487 | Everlasting Gobstopper, Lickable Wallpaper, Wonka Gum |
| **The Other Factory** | 35.117500 | -89.971107 | Hair Toffee, Kazookles |

### 2.2 Validation & Standardization Findings
Implemented in [`src/data_loader.py`](../src/data_loader.py), automated validation checks verified:
- **Completeness & Financial Identity:** Zero missing fields, zero non-positive `Sales`/`Cost`/`Units`/`Gross Profit` records, and zero discrepancies in `Sales - Cost = Gross Profit` (maximum floating-point residual `7.11e-15`). Zero rows required dropping (`10,194 -> 10,194`).
- **Division Label Discrepancy (`OTH-FIZ-56000`):** Six rows of *Fizzy Lifting Drinks* (`Product ID = OTH-FIZ-56000`) were labeled `Sugar` in the raw CSV despite carrying the `OTH-` SKU prefix and belonging to `Other` in the Products–Factories Correlation specification. Standardization aligns `OTH-FIZ-56000` to `Other` (while preserving a toggle in the dashboard to inspect raw vs. standardized aggregations).
- **Product Naming Consistency:** All **2,064** records of `"Wonka Bar -Scrumdiddlyumptious"` lacked a space after the hyphen compared with the four sibling Wonka bars; these were standardized to `"Wonka Bar - Scrumdiddlyumptious"`.
- **Postal Code Hygiene:** **449** East Coast U.S. postal codes had lost their leading zero due to integer serialization (e.g., `2138` → `02138`); 5-digit U.S. formatting was restored while leaving all 200 Canadian 3-character forward sortation areas intact.
- **Temporal Schema Observation:** `Order Date` spans `2024-01-02` to `2025-12-31`, whereas `Ship Date` spans `2026-06-30` to `2030-06-28` (a synthetic `904`–`1,642` day forward offset), and `Order ID` prefixes embed `2021`–`2024`. All temporal KPIs anchor strictly on `Order Date`.

---

## 3. Analytical Methodology & Key Performance Indicators

All KPIs are computed consistently in [`src/metrics.py`](../src/metrics.py):

- **Gross Margin (%):** $\frac{\text{Gross Profit}}{\text{Sales}} \times 100$
- **Profit per Unit ($):** $\frac{\text{Gross Profit}}{\text{Units}}$
- **Revenue Contribution (%):** $\frac{\text{SKU or Group Sales}}{\text{Total Sales}} \times 100$
- **Profit Contribution (%):** $\frac{\text{SKU or Group Gross Profit}}{\text{Total Gross Profit}} \times 100$
- **Margin Volatility (pp):** Sample standard deviation ($s$) of monthly blended Gross Margin (%) across active months for the portfolio or division.
- **Concentration Indices:** Cumulative Pareto shares at the 80% threshold and Herfindahl-Hirschman Index ($\text{HHI} = \sum_i s_i^2$, where $s_i$ is percentage share on a $0$–$10{,}000$ scale; $\text{HHI} > 2{,}500$ denotes high concentration).

---

## 4. Empirical Results & Exploratory Findings

### 4.1 Portfolio Trajectory (2024 vs. 2025)
Sales expanded **+44.6%** year-over-year from **$57,956.20** (4,181 lines; 15,899 units) in 2024 to **$83,827.43** (6,013 lines; 22,755 units) in 2025, while Gross Profit grew **+44.9%** from **$38,151.43** to **$55,291.37**. Portfolio blended gross margin remained steady at **65.83%** (2024) and **65.96%** (2025).

### 4.2 Product-Level Profitability & Margin Rankings
Every SKU maintains a fixed unit selling price and fixed unit manufacturing cost across all 2024–2025 orders (`0.00 pp` intra-SKU margin variance). Consequently, performance gaps across the 15 SKUs are structural rather than transactional:

| Profit Rank | Margin Rank | Product Name | Division | Factory | Units | Sales ($) | Cost ($) | Gross Profit ($) | Margin (%) | Profit / Unit ($) | Profit Share (%) | Segment |
| :---: | :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | 4 | Wonka Bar - Scrumdiddlyumptious | Chocolate | Lot's O' Nuts | 7,743 | 27,874.80 | 8,517.30 | 19,357.50 | 69.44% | 2.50 | 20.72% | Core Profit Engine |
| 2 | 6 | Wonka Bar - Triple Dazzle Caramel | Chocolate | Wicked Choccy's | 7,596 | 28,485.00 | 9,874.80 | 18,610.20 | 65.33% | 2.45 | 19.92% | Core Profit Engine |
| 3 | 7 | Wonka Bar - Milk Chocolate | Chocolate | Wicked Choccy's | 8,267 | 26,867.75 | 9,424.38 | 17,443.37 | 64.92% | 2.11 | 18.67% | Core Profit Engine |
| 4 | 3 | Wonka Bar - Nutty Crunch Surprise | Chocolate | Lot's O' Nuts | 6,755 | 23,574.95 | 6,755.00 | 16,819.95 | 71.35% | 2.49 | 18.00% | Core Profit Engine |
| 5 | 5 | Wonka Bar - Fudge Mallows | Chocolate | Lot's O' Nuts | 6,914 | 24,890.40 | 8,296.80 | 16,593.60 | 66.67% | 2.40 | 17.76% | Core Profit Engine |
| 6 | 11 | Lickable Wallpaper | Other | Secret Factory | 393 | 7,860.00 | 3,930.00 | 3,930.00 | 50.00% | 10.00 | 4.21% | Core Profit Engine |
| 7 | 10 | Wonka Gum | Other | Secret Factory | 478 | 597.50 | 286.80 | 310.70 | 52.00% | 0.65 | 0.33% | Low-Volume Steady |
| 8 | 1 | Everlasting Gobstopper | Sugar | Secret Factory | 13 | 130.00 | 26.00 | 104.00 | 80.00% | 8.00 | 0.11% | High-Margin Gem |
| 9 | 15 | Kazookles | Other | The Other Factory | 371 | 1,205.75 | 1,113.00 | 92.75 | 7.69% | 0.25 | 0.10% | Cost-Heavy Risk |
| 10 | 2 | Hair Toffee | Sugar | The Other Factory | 17 | 76.50 | 17.00 | 59.50 | 77.78% | 3.50 | 0.06% | High-Margin Gem |
| 11 | 9 | Fizzy Lifting Drinks | Other | Sugar Shack | 21 | 78.75 | 31.50 | 47.25 | 60.00% | 2.25 | 0.05% | Low-Volume Steady |
| 12 | 8 | Laffy Taffy | Sugar | Sugar Shack | 27 | 53.73 | 20.25 | 33.48 | 62.31% | 1.24 | 0.04% | Low-Volume Steady |
| 13 | 12 | SweeTARTS | Sugar | Sugar Shack | 41 | 61.50 | 32.80 | 28.70 | 46.67% | 0.70 | 0.03% | Low-Margin Tail |
| 14 | 13 | Nerds | Sugar | Sugar Shack | 10 | 15.00 | 8.00 | 7.00 | 46.67% | 0.70 | 0.01% | Low-Margin Tail |
| 15 | 14 | Fun Dip | Sugar | Sugar Shack | 8 | 12.00 | 7.20 | 4.80 | 40.00% | 0.60 | 0.01% | Low-Margin Tail |

![Product Profit and Margin Leaderboard](../reports/figures/fig1_product_profit_margin.png)

Three strategic product clusters emerge immediately:
1. **Core Profit Engines:** The five *Wonka Bar* variants combine high velocity (6,755–8,267 units) with strong margins (**64.92%–71.35%**). Notably, *Triple Dazzle Caramel* leads in revenue (**$28,485.00**), while *Scrumdiddlyumptious* leads in gross profit (**$19,357.50**) due to its lower unit cost (**$1.10** vs. **$1.30**). *Lickable Wallpaper* contributes **$3,930.00** profit at **$10.00**/unit profit (highest dollar profit per unit in the catalog) on **50.00%** margin.
2. **High-Sales / Margin-Trap Outlier (*Kazookles*):** *Kazookles* generates **$1,205.75** in sales (#7 overall—more than double *Wonka Gum* and 3.46x the entire *Sugar* division), yet costs **$3.00** to manufacture against a **$3.25** price. It returns only **$0.25/unit** (**7.69%** gross margin) and **$92.75** total profit while consuming **$1,113.00** in manufacturing cost.
3. **Under-Commercialized High-Margin Gems vs. Low-Velocity Tail:** *Everlasting Gobstopper* (**80.00%** margin, **$8.00/unit**) and *Hair Toffee* (**77.78%** margin, **$3.50/unit**) rank #1 and #2 in margin efficiency, yet sold just 13 and 17 units respectively. Meanwhile, *Fun Dip* (**40.00%**, $4.80 profit), *Nerds* (**46.67%**, $7.00 profit), and *SweeTARTS* (**46.67%**, $28.70 profit) generate negligible profit across two full years.

### 4.3 Division & Manufacturing Factory Performance

| Division | SKUs | Orders | Units | Sales ($) | Gross Profit ($) | Blended Margin (%) | Monthly Volatility (pp) | Rev Share (%) | Profit Share (%) | Gap (pp) |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Chocolate** | 5 | 8,205 | 37,275 | 131,692.90 | 88,824.62 | 67.45% | 0.24 pp | 92.88% | 95.06% | +2.17 pp |
| **Other** | 4 | 310 | 1,263 | 9,742.00 | 4,380.70 | 44.97% | 9.60 pp | 6.87% | 4.69% | -2.18 pp |
| **Sugar** | 6 | 34 | 116 | 348.73 | 237.48 | 68.10% | 12.50 pp | 0.25% | 0.25% | +0.01 pp |

*(Note: Under unstandardized raw CSV labels where `OTH-FIZ-56000` remains in `Sugar`, `Other` reports 44.84% margin across 3 SKUs and `Sugar` reports 66.61% across 7 SKUs.)*

![Division and Factory Performance](../reports/figures/fig2_division_factory_performance.png)

- **Division Imbalance:** *Chocolate* produces a **+2.17 pp** positive profit-to-revenue gap, whereas *Other* suffers a **-2.18 pp** structural drag (contributing **6.87%** of revenue but only **4.69%** of gross profit) because *Kazookles* accounts for 12.4% of division revenue at 7.69% margin. *Sugar* ties up **40% of total SKU breadth (6 of 15 products)** for just **0.25%** of sales and profit.
- **Factory Concentration & Margin Spread:** *Lot's O' Nuts* (**$52,771.05** profit, **69.13%** margin, **56.47%** share) and *Wicked Choccy's* (**$36,053.57** profit, **65.13%** margin, **38.58%** share) generate **95.06%** of company profit (Factory Profit HHI = **4,700**). Conversely, *The Other Factory* blends down to an **11.87% gross margin** (**$152.25** profit on **$1,282.25** sales) because *Kazookles* comprises 371 of its 388 shipped units.

### 4.4 Mix-Driven Margin Volatility Over Time
![Monthly Margin Volatility](../reports/figures/fig4_monthly_margin_volatility.png)

Because SKU unit prices and costs never vary, portfolio monthly margin volatility is remarkably low (**0.53 pp** standard deviation, fluctuating smoothly between **64.54%** in 2024-03 and **66.75%** in 2025-01). By contrast, smaller divisions exhibit severe **mix-driven volatility**:
- *Other* swings across **9.60 pp** monthly std dev—dropping as low as **14.29%** in months dominated by *Kazookles* orders and recovering to **50.16%** when *Lickable Wallpaper* and *Wonka Gum* lead.
- *Sugar* fluctuates across **12.50 pp** monthly std dev (with 8 zero-order months in 2024–2025), swinging between **46.67%** (*SweeTARTS/Nerds*) and **80.00%** (*Everlasting Gobstopper*).

### 4.5 Cost Structure Diagnostics & Pareto Concentration
![Cost Structure and Pareto Concentration](../reports/figures/fig3_cost_pareto_diagnostics.png)

- **Pareto Concentration:** Exactly **5 of 15 SKUs (33.3%)** are required to surpass the 80% threshold for both revenue and profit—reaching **92.88% of cumulative revenue** and **95.06% of cumulative profit** (top 4 reach **76.26%** revenue and **77.30%** profit). Division Profit HHI stands at **9,058** and Product Profit HHI at **1,831**, signaling acute single-category and dual-factory vulnerability.
- **Geographic Concentration & Margin Drag:** The **Pacific (32.63% profit share)** and **Atlantic (28.87%)** regions drive over 61% of total profit. At the state level, **California** (**1,686 orders / 19.72%**, $27,917.40 sales, 66.19% margin), **New York** (**942 orders / 11.02%**, $15,541.03, 65.78%), and **Texas** (**833 orders / 9.74%**, $13,416.09, 66.41%) concentrate **40.48%** of all order volume. Meanwhile, smaller markets such as **Alberta (61.53%)**, **New Hampshire (61.77%)**, **Nevada (61.82%)**, **Rhode Island (62.28%)**, and **Alabama (62.52%)** record the lowest blended margins—not from regional discounting, but because **10%–34%** of their local sales stem from *Kazookles* and *Lickable Wallpaper* orders.

---

## 5. Strategic Recommendations & Quantified Impact

1. **Immediate Repricing or Cost Renegotiation on *Kazookles* (`OTH-KAZ-38000`):**  
   At **$3.25** price and **$3.00** cost (**7.69%** margin), *Kazookles* destroys capital efficiency. Raising unit price to **$5.00** (achieving a **40.0%** margin at constant 371-unit demand) increases SKU profit from **$92.75 to $742.00 (+$649.25, +700%)**. Alternatively, renegotiating manufacturing cost at *The Other Factory* down from **$3.00 to $1.625** restores a **50.0%** margin (**+$510.13** profit). If neither is commercially viable, discontinue or restrict *Kazookles* to bundled promotions.
2. **Rationalize or Bundle the Low-Velocity *Sugar* Tail (*Fun Dip*, *Nerds*, *SweeTARTS*):**  
   These three SKUs account for 20% of catalog SKU count while generating just **$40.50** in combined two-year gross profit (<0.05% of total profit) at **40%–47%** margins. Consolidating them into multi-SKU variety packs or minimum-case B2B thresholds eliminates picking and inventory overhead at *Sugar Shack*.
3. **Aggressively Cross-Sell High-Margin Niche SKUs (*Everlasting Gobstopper* & *Hair Toffee*):**  
   With **80.00%** (**$8.00/unit**) and **77.78%** (**$3.50/unit**) margins, cross-selling these two SKUs alongside high-volume *Chocolate* orders in top states (CA, NY, TX) offers immediate profit accretion and reduces reliance on *Chocolate*.
4. **De-Risk Dual-Factory & Single-Division Dependency:**  
   With **95.06%** of gross profit tied to *Chocolate* across *Lot's O' Nuts* and *Wicked Choccy's*, supply disruption at either facility threatens enterprise earnings. Nassau Candy should establish secondary chocolate production qualification at *Secret Factory* and build safety-stock buffers ahead of Q4 seasonal peaks (September–December account for over 42% of annual volume).

---

## 6. Conclusion

By integrating financial validation, product-level unit economics, factory footprint mapping, and Pareto dependency diagnostics, this analysis shifts Nassau Candy Distributor from reactive revenue tracking to margin-centric portfolio governance. Paired with the interactive Streamlit decision platform (`app.py`), pricing, procurement, and merchandising teams gain immediate visibility to eliminate cost-heavy margin leakage, rationalize underperforming SKUs, and scale high-margin growth.
