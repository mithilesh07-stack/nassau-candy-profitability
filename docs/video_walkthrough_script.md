# Submission Video Recording Guide & Scripts

Your project submission form requires two video links (`https://...` URLs via YouTube Unlisted, Loom, or Google Drive):
1. **Project Explanation Video Link** (recommended: 3–4 minutes screen recording with Streamlit app live)
2. **Internship Experience & Feedback Video Link** (recommended: 1.5–2 minutes webcam or voice-over)

---

## 1. Project Explanation Video Script (~3.5 Minutes)

### Setup Before Recording
1. Start the app locally: `streamlit run app.py` (or open your deployed Streamlit Community Cloud URL).
2. Keep the browser zoomed comfortably (100%) and have `docs/research_paper.md` open in a second tab if you want to briefly flash the executive findings.

### Scene-by-Scene Walkthrough
- **[0:00–0:35] Problem & Business Context**
  > "Hi everyone! Today I'm walking through my **Product Line Profitability & Margin Performance Analysis** built for **Nassau Candy Distributor** (`nassaucandy.com`). In wholesale confectionery distribution, sales volume alone can be misleading—high-revenue items can hide heavy manufacturing costs and erode overall margins. Using 10,194 order line items across 2024–2025 covering 15 SKUs, 3 divisions, and 5 manufacturing factories, I built a full analytical pipeline, research report, and this interactive Streamlit dashboard."

- **[0:35–1:15] Data Cleaning & KPI Strip (Show Sidebar & Expander)**
  > "First, in the sidebar, users can filter by order date range, product division, customer region, margin risk threshold, and product search. We also have a label standardization toggle—during data validation, I caught two real data quality quirks: missing hyphen spacing in *Wonka Bar - Scrumdiddlyumptious* (2,064 rows), 449 East Coast US ZIP codes missing leading zeroes, and `OTH-FIZ-56000` (*Fizzy Lifting Drinks*), which was labeled `Sugar` in the raw CSV despite its `OTH-` SKU prefix and `Other` mapping in the product-factory table. Across all 10,194 records, total sales are **$141,783.63**, gross profit is **$93,442.80**, and our blended gross margin is **65.91%**."

- **[1:15–2:00] Tab 1: Product Profitability Overview**
  > "In the **Product Profitability Overview**, we immediately see the top profit drivers versus margin leaders. Notice that while the five Chocolate Wonka bars drive **$88,824.62** in gross profit, the *highest-margin* SKUs in the entire catalog are actually **Everlasting Gobstopper (80.0%)** and **Hair Toffee (77.8%)**—yet they sold only 13 and 17 units respectively! On the flip side, **Kazookles** generates **$1,205.75** in revenue—outselling *Wonka Gum* and the entire *Sugar* division—yet delivers only **$92.75** in gross profit at a **7.69% margin**."

- **[2:00–2:35] Tab 2: Division & Factory Performance**
  > "Moving to **Division & Factory Performance**, we uncover a severe structural imbalance: **Chocolate** generates **92.88% of revenue** and **95.06% of profit**, while **Sugar** accounts for 40% of our catalog SKUs (6 products) but just **0.25% of revenue**. Looking at the monthly margin volatility chart, individual SKU margins never change because unit prices and costs are fixed; instead, portfolio and division volatility—like *Other* swinging between **14.3% and 50.2%**—is driven entirely by order mix shifts. Below, the US Factory Map shows our 5 plants, highlighting that *Lot's O' Nuts* and *Wicked Choccy's* produce 95% of company profit, while *The Other Factory* runs at an **11.87% blended margin** due to *Kazookles*."

- **[2:35–3:15] Tab 3 & Tab 4: Cost Diagnostics, Simulator & Pareto Concentration**
  > "In **Cost vs Margin Diagnostics**, the Cost-vs-Sales scatter plot places *Kazookles* dangerously close to the 0% break-even line with a **92.3% cost-to-sales ratio**. Using the built-in **Repricing & Cost Renegotiation Simulator**, if we reprice *Kazookles* from **$3.25 to $5.00** (achieving a 40% margin), gross profit jumps by **+$649.25** (+700% SKU profit lift) even without additional volume. Finally, in **Profit Concentration (Pareto) & Risk**, just **5 out of 15 SKUs (33.3%)** generate **92.88% of revenue** and **95.06% of profit** (crossing the 80% threshold at the 5th SKU), with a Division Profit HHI above **9,000**—signaling extreme dependency risk alongside high order density in California, New York, and Texas."

- **[3:15–3:35] Closing**
  > "All code, automated unit tests, the research paper, and executive summary are available in the GitHub repository linked in my submission. Thank you!"

---

## 2. Internship Experience & Feedback Video Script (~1.5–2 Minutes)

Adapt the bracketed personal details cleanly to match your own voice:

- **Opening**:
  > "Hello everyone, my name is [Your Name], and I recently completed my Data Analytics project on **Product Line Profitability & Margin Performance Analysis for Nassau Candy Distributor**."
- **Key Technical & Analytical Learnings**:
  > "This project pushed me to look past surface-level sales rankings and build a structured financial diagnostics workflow. Three takeaways stood out for me:
  > 1. **Data Auditing Matters**: Even clean datasets with zero nulls hide structural discrepancies—like US ZIP codes missing leading zeroes, synthetic ship-date offsets, and SKU division mismatches (`OTH-FIZ-56000`).
  > 2. **Volume ≠ Profit**: Seeing how *Kazookles* generated over $1,200 in sales while returning less than $93 in profit made cost-to-sales diagnostics and unit economics concrete.
  > 3. **Decision Tools Over Static Slides**: Translating static EDA into an interactive Streamlit dashboard with threshold sliders and a live repricing simulator helps business teams actually act on the insights."
- **Feedback & Closing**:
  > "The real-world problem framing—connecting product-level financials, factory footprints, and Pareto concentration risk—made this a rewarding hands-on experience. Thank you to the mentors and reviewers for the guidance and project structure!"
