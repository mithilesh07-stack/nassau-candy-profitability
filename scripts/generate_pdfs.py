"""
generate_pdfs.py
Generates two polished PDFs for the Nassau Candy project submission:
  1. reports/Nassau_Candy_Research_Paper.pdf
  2. reports/Nassau_Candy_Executive_Summary.pdf

Uses fpdf2 (FPDF2). Run from the project root:
    python scripts/generate_pdfs.py
"""

from __future__ import annotations
import os
import sys
import textwrap
from pathlib import Path
from fpdf import FPDF
from fpdf.enums import XPos, YPos

ROOT = Path(__file__).parent.parent
FIGURES = ROOT / "reports" / "figures"
OUT_DIR = ROOT / "reports"

# ---------------------------------------------------------------------------
# Colour palette & typography constants
# ---------------------------------------------------------------------------
NASSAU_PURPLE  = (88,  28, 135)   # deep purple
NASSAU_GOLD    = (202, 138,   4)  # amber / gold
NASSAU_LIGHT   = (245, 240, 255)  # lavender-white section backgrounds
BODY_GREY      = (30,  30,  30)   # near-black body text
HEADER_GREY    = (60,  60,  60)
TABLE_ALT      = (243, 240, 255)  # alternating row tint

FONT_BODY   = 10
FONT_SMALL  =  8
FONT_H1     = 16
FONT_H2     = 13
FONT_H3     = 11
LINE_HEIGHT = 5.5
MARGIN      = 18   # mm

# ---------------------------------------------------------------------------
# Helper: safe multi-line cell writer
# ---------------------------------------------------------------------------

def wrap_text(pdf: FPDF, text: str, w: float, h: float = LINE_HEIGHT,
              border=0, align="L", fill=False):
    """Write multi-line wrapped text respecting the given cell width."""
    lines = pdf.multi_cell(w, h, text, border=border, align=align, fill=fill,
                           new_x=XPos.LMARGIN, new_y=YPos.NEXT)
    return lines


# ===========================================================================
# Base PDF class with header/footer
# ===========================================================================

class NassauPDF(FPDF):
    def __init__(self, title: str, subtitle: str = ""):
        super().__init__(orientation="P", unit="mm", format="A4")
        self.set_margins(MARGIN, MARGIN, MARGIN)
        self.set_auto_page_break(auto=True, margin=MARGIN)
        self.doc_title = title
        self.doc_subtitle = subtitle
        self.set_title(title)
        self.set_author("Nassau Candy Profitability Analytics Team")
        self.set_creator("fpdf2 / Python")

    # ---- cover-page gradient stripe ----
    def _stripe(self, y: float, h: float, r: int, g: int, b: int, alpha: int = 255):
        self.set_fill_color(r, g, b)
        self.rect(0, y, 210, h, style="F")

    def cover_page(self):
        self.add_page()
        # purple header band
        self._stripe(0, 55, *NASSAU_PURPLE)
        # title
        self.set_xy(MARGIN, 10)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 18)
        self.multi_cell(210 - 2 * MARGIN, 8, self.doc_title,
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        # subtitle
        self.set_font("Helvetica", "", 11)
        self.set_text_color(230, 220, 255)
        self.set_x(MARGIN)
        self.multi_cell(210 - 2 * MARGIN, 6, self.doc_subtitle,
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)

        # gold divider
        self._stripe(55, 3, *NASSAU_GOLD)

        # meta-info block
        self.set_text_color(*BODY_GREY)
        self.set_font("Helvetica", "", 10)
        meta_lines = [
            ("Organization:",   "Nassau Candy Distributor -- nassaucandy.com"),
            ("Analytical Scope:", "10,194 Order Lines | 15 SKUs | 3 Divisions | 5 Factories"),
            ("Period:",          "January 2024 - December 2025"),
            ("Prepared by:",     "Product Analytics & Profitability Team"),
            ("Date:",            "November 2026"),
        ]
        y = 68
        for label, value in meta_lines:
            self.set_xy(MARGIN, y)
            self.set_font("Helvetica", "B", 10)
            self.cell(45, 6, label)
            self.set_font("Helvetica", "", 10)
            self.cell(0, 6, value)
            y += 7

        # tagline
        self.set_xy(MARGIN, y + 6)
        self.set_font("Helvetica", "I", 10)
        self.set_text_color(*NASSAU_PURPLE)
        self.multi_cell(210 - 2 * MARGIN, 6,
            "Transforming order-level transaction data into margin-centric portfolio intelligence.",
            new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def header(self):
        if self.page_no() == 1:
            return
        self.set_fill_color(*NASSAU_PURPLE)
        self.rect(0, 0, 210, 10, style="F")
        self.set_font("Helvetica", "B", 8)
        self.set_text_color(255, 255, 255)
        self.set_xy(MARGIN, 2)
        self.cell(0, 6, self.doc_title, align="L")
        self.set_font("Helvetica", "", 8)
        self.cell(0, 6, f"Page {self.page_no()}", align="R",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*BODY_GREY)
        self.ln(2)

    def footer(self):
        if self.page_no() == 1:
            return
        self.set_y(-13)
        self.set_fill_color(*NASSAU_GOLD)
        self.rect(0, self.get_y(), 210, 0.5, style="F")
        self.set_font("Helvetica", "I", 7)
        self.set_text_color(120, 120, 120)
        self.cell(0, 8, "Nassau Candy Distributor -- Confidential Analytics Report | nassaucandy.com",
                  align="C", new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    # ---- section heading helpers ----
    def h1(self, text: str):
        self.ln(4)
        self.set_fill_color(*NASSAU_PURPLE)
        self.rect(MARGIN, self.get_y(), 210 - 2 * MARGIN, 0.6, style="F")
        self.ln(1)
        self.set_font("Helvetica", "B", FONT_H1)
        self.set_text_color(*NASSAU_PURPLE)
        self.multi_cell(0, 8, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*BODY_GREY)
        self.ln(1)

    def h2(self, text: str):
        self.ln(3)
        self.set_font("Helvetica", "B", FONT_H2)
        self.set_text_color(*NASSAU_PURPLE)
        self.cell(0, 7, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        # gold underline
        self.set_fill_color(*NASSAU_GOLD)
        self.rect(MARGIN, self.get_y(), 60, 0.5, style="F")
        self.ln(2)
        self.set_text_color(*BODY_GREY)

    def h3(self, text: str):
        self.ln(2)
        self.set_font("Helvetica", "B", FONT_H3)
        self.set_text_color(*HEADER_GREY)
        self.cell(0, 6, text, new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*BODY_GREY)
        self.ln(1)

    def body(self, text: str, indent: int = 0):
        self.set_font("Helvetica", "", FONT_BODY)
        self.set_text_color(*BODY_GREY)
        x = MARGIN + indent
        w = 210 - 2 * MARGIN - indent
        self.set_x(x)
        self.multi_cell(w, LINE_HEIGHT, text,
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.ln(0.5)

    def bullet(self, text: str, indent: int = 4):
        self.set_font("Helvetica", "", FONT_BODY)
        self.set_text_color(*BODY_GREY)
        x = MARGIN + indent
        w = 210 - 2 * MARGIN - indent
        self.set_x(x)
        lines = text.split("\n")
        self.set_x(x)
        self.multi_cell(w, LINE_HEIGHT, f"-  {lines[0]}",
                        new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        for extra in lines[1:]:
            self.set_x(x + 4)
            self.multi_cell(w - 4, LINE_HEIGHT, extra,
                            new_x=XPos.LMARGIN, new_y=YPos.NEXT)

    def kpi_box(self, items: list[tuple[str, str]]):
        """Render a row of KPI summary boxes (label, value)."""
        n = len(items)
        bw = (210 - 2 * MARGIN) / n
        y0 = self.get_y()
        for i, (label, value) in enumerate(items):
            x = MARGIN + i * bw
            self.set_fill_color(*NASSAU_LIGHT)
            self.rect(x, y0, bw - 1, 18, style="F")
            self.set_fill_color(*NASSAU_PURPLE)
            self.rect(x, y0, bw - 1, 1.5, style="F")
            self.set_xy(x + 1, y0 + 2.5)
            self.set_font("Helvetica", "B", 14)
            self.set_text_color(*NASSAU_PURPLE)
            self.cell(bw - 2, 7, value, align="C",
                      new_x=XPos.RIGHT, new_y=YPos.TOP)
            self.set_xy(x + 1, y0 + 10)
            self.set_font("Helvetica", "", 7)
            self.set_text_color(*HEADER_GREY)
            self.cell(bw - 2, 5, label, align="C",
                      new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.set_xy(MARGIN, y0 + 20)
        self.set_text_color(*BODY_GREY)

    def insert_figure(self, path: Path, caption: str, w: float = 165):
        if not path.exists():
            self.body(f"[Figure not found: {path.name}]")
            return
        # center
        x = MARGIN + (210 - 2 * MARGIN - w) / 2
        y = self.get_y() + 1
        if y + 80 > 277:   # near bottom -> new page
            self.add_page()
            y = self.get_y()
        self.image(str(path), x=x, y=y, w=w)
        h = w * 0.5          # rough aspect
        self.set_xy(MARGIN, y + h + 2)
        self.set_font("Helvetica", "I", FONT_SMALL)
        self.set_text_color(100, 100, 100)
        self.cell(0, 4, caption, align="C",
                  new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        self.set_text_color(*BODY_GREY)
        self.ln(2)

    def simple_table(self, headers: list[str], rows: list[list[str]],
                     col_widths: list[float] | None = None):
        """Render a simple bordered table."""
        n = len(headers)
        total_w = 210 - 2 * MARGIN
        if col_widths is None:
            col_widths = [total_w / n] * n

        # Header row
        self.set_fill_color(*NASSAU_PURPLE)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", FONT_SMALL)
        for i, h in enumerate(headers):
            self.cell(col_widths[i], 6, h, border=0, align="C", fill=True,
                      new_x=XPos.RIGHT, new_y=YPos.TOP)
        self.ln(6)

        # Data rows
        self.set_font("Helvetica", "", FONT_SMALL)
        for ri, row in enumerate(rows):
            fill = ri % 2 == 1
            if fill:
                self.set_fill_color(*TABLE_ALT)
                self.set_text_color(*BODY_GREY)
            else:
                self.set_fill_color(255, 255, 255)
                self.set_text_color(*BODY_GREY)
            for ci, cell_text in enumerate(row):
                self.cell(col_widths[ci], 5.2, str(cell_text), border=0,
                          align="C" if ci > 0 else "L", fill=True,
                          new_x=XPos.RIGHT, new_y=YPos.TOP)
            self.ln(5.2)

        # bottom border line
        self.set_fill_color(*NASSAU_GOLD)
        self.rect(MARGIN, self.get_y(), total_w, 0.5, style="F")
        self.ln(2)
        self.set_text_color(*BODY_GREY)


# ===========================================================================
# RESEARCH PAPER PDF
# ===========================================================================

def build_research_paper() -> Path:
    pdf = NassauPDF(
        "Product Line Profitability & Margin Performance Analysis",
        "Nassau Candy Distributor -- Full Research Paper | November 2026"
    )
    pdf.cover_page()

    # ---- TABLE OF CONTENTS (manual) ----
    pdf.add_page()
    pdf.h1("Table of Contents")
    toc = [
        ("1.",  "Background & Business Context", "3"),
        ("2.",  "Dataset Overview & Data Cleaning Audit", "3"),
        ("3.",  "Analytical Methodology & KPIs", "4"),
        ("4.",  "Empirical Results & Exploratory Findings", "4"),
        ("4.1", "Portfolio Trajectory (2024 vs. 2025)", "4"),
        ("4.2", "Product-Level Profitability & Margin Rankings", "5"),
        ("4.3", "Division & Manufacturing Factory Performance", "6"),
        ("4.4", "Mix-Driven Margin Volatility Over Time", "7"),
        ("4.5", "Cost Structure Diagnostics & Pareto Concentration", "7"),
        ("5.",  "Strategic Recommendations & Quantified Impact", "8"),
        ("6.",  "Conclusion", "9"),
    ]
    pdf.set_font("Helvetica", "", FONT_BODY)
    for num, title, pg in toc:
        pdf.set_x(MARGIN)
        dots_w = 210 - 2 * MARGIN - 10 - 10
        label = f"{num}  {title}"
        pdf.cell(10, 6, num, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.cell(dots_w, 6, title, new_x=XPos.RIGHT, new_y=YPos.TOP)
        pdf.set_font("Helvetica", "B", FONT_BODY)
        pdf.cell(10, 6, pg, align="R", new_x=XPos.LMARGIN, new_y=YPos.NEXT)
        pdf.set_font("Helvetica", "", FONT_BODY)

    # ---- ABSTRACT ----
    pdf.add_page()
    pdf.h1("Abstract")
    pdf.body(
        "In wholesale confectionery distribution, gross sales volume frequently obscures true financial "
        "performance. High-velocity SKUs can quietly erode enterprise profitability when manufacturing "
        "costs absorb most of the selling price, while high-margin niche items may remain under-merchandised "
        "despite superior unit economics."
    )
    pdf.body(
        "Using 10,194 order records spanning January 2024 through December 2025, this study evaluates "
        "product-line profitability, division efficiency, factory concentration, cost structures, and "
        "Pareto dependency for Nassau Candy Distributor."
    )
    pdf.ln(2)
    pdf.kpi_box([
        ("Total Sales",     "$141,783.63"),
        ("Total Cost",      "$48,340.83"),
        ("Gross Profit",    "$93,442.80"),
        ("Blended Margin",  "65.91%"),
        ("Avg Profit/Unit", "$2.42"),
    ])
    pdf.ln(3)
    pdf.body(
        "Profitability is extraordinarily concentrated: 5 of 15 products (33.3% of the catalog)--all "
        "belonging to the Chocolate division--account for 92.88% of revenue and 95.06% of total gross "
        "profit (Division Profit HHI = 9,058). Conversely, Kazookles (OTH-KAZ-38000) generates $1,205.75 "
        "in revenue but delivers just $92.75 in gross profit at a 7.69% gross margin. Meanwhile, "
        "Everlasting Gobstopper (80.00% margin, $8.00/unit) and Hair Toffee (77.78% margin, $3.50/unit) "
        "achieve the portfolio's highest margins yet combined for only 30 units sold across two years."
    )

    # ---- SECTION 1 ----
    pdf.h1("1.  Background & Business Context")
    pdf.body(
        "Founded in 1920 and headquartered in Hicksville, New York, Nassau Candy Distributor "
        "(nassaucandy.com) is a national B2B wholesale distributor of bulk candy, specialty chocolates, "
        "confections, and gourmet foods with distribution facilities across New York, Michigan, Florida, "
        "Texas, and California. Because B2B wholesale margins are sensitive to raw ingredient expenses, "
        "manufacturing overhead, and SKU-mix shifts across geographic territories, relying on top-line "
        "sales rankings leads to reactive pricing and misallocated promotional budgets."
    )
    pdf.body("This project addresses four core analytical gaps:")
    pdf.bullet("Identifying which product lines and factories truly drive gross margin and absolute profit.")
    pdf.bullet("Detecting high-sales products that mask weak unit economics and margin risk.")
    pdf.bullet("Quantifying structural profitability imbalances and mix-driven margin volatility across divisions.")
    pdf.bullet("Measuring Pareto profit concentration and geographic/factory over-dependency risks.")

    # ---- SECTION 2 ----
    pdf.h1("2.  Dataset Overview & Data Cleaning Audit")
    pdf.h2("2.1  Schema & Enrichment")
    pdf.body(
        "The transactional dataset contains 10,194 records across 18 attributes: Row ID, Order ID, "
        "Order Date, Ship Date, Ship Mode, Customer ID, Country/Region, City, State/Province, Postal Code, "
        "Division, Region, Product ID, Product Name, Sales, Units, Gross Profit, and Cost. Transactions "
        "cover 59 states and provinces across the United States (9,994 lines) and Canada (200 lines) from "
        "2024-01-02 to 2025-12-31. Each product maps deterministically to one of five manufacturing "
        "facilities via the official product-factory correlation specification:"
    )
    pdf.simple_table(
        ["Factory", "Lat", "Lon", "Assigned Products"],
        [
            ["Lot's O' Nuts",    "32.88", "-111.77", "Wonka Bar - Nutty Crunch Surprise, Fudge Mallows, Scrumdiddlyumptious"],
            ["Wicked Choccy's",  "32.08", "-81.09",  "Wonka Bar - Milk Chocolate, Triple Dazzle Caramel"],
            ["Sugar Shack",      "48.12", "-96.18",  "Laffy Taffy, SweeTARTS, Nerds, Fun Dip, Fizzy Lifting Drinks"],
            ["Secret Factory",   "41.45", "-90.57",  "Everlasting Gobstopper, Lickable Wallpaper, Wonka Gum"],
            ["The Other Factory","35.12", "-89.97",  "Hair Toffee, Kazookles"],
        ],
        [38, 14, 14, 108]
    )

    pdf.h2("2.2  Validation & Standardization Findings")
    pdf.bullet(
        "Completeness & Financial Identity: Zero missing fields, zero non-positive Sales/Cost/Units/Gross "
        "Profit records, and zero discrepancies in Sales - Cost = Gross Profit (maximum floating-point "
        "residual 7.11e-15). Zero rows required dropping (10,194 -> 10,194)."
    )
    pdf.bullet(
        "Division Label Discrepancy (OTH-FIZ-56000): Six rows of Fizzy Lifting Drinks were labeled 'Sugar' "
        "in the raw CSV despite carrying the OTH- SKU prefix and belonging to 'Other' per the Products-"
        "Factories Correlation specification. Standardized to Other."
    )
    pdf.bullet(
        "Product Naming Consistency: All 2,064 records of 'Wonka Bar -Scrumdiddlyumptious' lacked a space "
        "after the hyphen; standardized to 'Wonka Bar - Scrumdiddlyumptious'."
    )
    pdf.bullet(
        "Postal Code Hygiene: 449 East Coast U.S. postal codes had lost their leading zero due to integer "
        "serialization (e.g., 2138 -> 02138); 5-digit U.S. formatting restored."
    )
    pdf.bullet(
        "Temporal Schema Observation: Order Date spans 2024-01-02 to 2025-12-31, while Ship Date spans "
        "2026-06-30 to 2030-06-28 (a synthetic 904-1,642 day forward offset). All KPIs anchor on Order Date."
    )

    # ---- SECTION 3 ----
    pdf.h1("3.  Analytical Methodology & Key Performance Indicators")
    pdf.body("All KPIs are computed consistently in src/metrics.py:")
    pdf.bullet("Gross Margin (%): Gross Profit / Sales × 100")
    pdf.bullet("Profit per Unit ($): Gross Profit / Units")
    pdf.bullet("Revenue Contribution (%): SKU or Group Sales / Total Sales × 100")
    pdf.bullet("Profit Contribution (%): SKU or Group Gross Profit / Total Gross Profit × 100")
    pdf.bullet("Margin Volatility (pp): Sample standard deviation of monthly blended Gross Margin (%) across active months.")
    pdf.bullet(
        "Concentration Indices: Cumulative Pareto shares at the 80% threshold and Herfindahl-Hirschman "
        "Index (HHI = sum of squared percentage shares on a 0-10,000 scale; HHI > 2,500 denotes high "
        "concentration)."
    )

    # ---- SECTION 4 ----
    pdf.h1("4.  Empirical Results & Exploratory Findings")
    pdf.h2("4.1  Portfolio Trajectory (2024 vs. 2025)")
    pdf.body(
        "Sales expanded +44.6% year-over-year from $57,956.20 (4,181 lines; 15,899 units) in 2024 to "
        "$83,827.43 (6,013 lines; 22,755 units) in 2025, while Gross Profit grew +44.9% from $38,151.43 "
        "to $55,291.37. Portfolio blended gross margin remained steady at 65.83% (2024) and 65.96% (2025), "
        "confirming that growth was volume-driven rather than margin-dilutive."
    )

    pdf.h2("4.2  Product-Level Profitability & Margin Rankings")
    pdf.body(
        "Every SKU maintains a fixed unit selling price and manufacturing cost across all 2024-2025 orders "
        "(0.00 pp intra-SKU margin variance). Consequently, performance gaps across the 15 SKUs are "
        "structural rather than transactional."
    )
    # product table
    pdf.simple_table(
        ["Product", "Division", "Units", "Sales ($)", "GP ($)", "Margin", "GP/Unit", "Segment"],
        [
            ["Wonka Bar - Scrumdiddlyumptious", "Choc",  "7,743", "27,874.80", "19,357.50", "69.44%", "$2.50", "Core Engine"],
            ["Wonka Bar - Triple Dazzle Caramel","Choc", "7,596", "28,485.00", "18,610.20", "65.33%", "$2.45", "Core Engine"],
            ["Wonka Bar - Milk Chocolate",       "Choc", "8,267", "26,867.75", "17,443.37", "64.92%", "$2.11", "Core Engine"],
            ["Wonka Bar - Nutty Crunch Surprise","Choc", "6,755", "23,574.95", "16,819.95", "71.35%", "$2.49", "Core Engine"],
            ["Wonka Bar - Fudge Mallows",        "Choc", "6,914", "24,890.40", "16,593.60", "66.67%", "$2.40", "Core Engine"],
            ["Lickable Wallpaper",               "Other","393",   "7,860.00",  "3,930.00",  "50.00%", "$10.00","Core Engine"],
            ["Wonka Gum",                        "Other","478",   "597.50",    "310.70",    "52.00%", "$0.65", "Low-Vol Steady"],
            ["Everlasting Gobstopper",           "Sugar","13",    "130.00",    "104.00",    "80.00%", "$8.00", "High-Margin Gem"],
            ["Kazookles",                        "Other","371",   "1,205.75",  "92.75",     "7.69%",  "$0.25", "Cost-Heavy Risk"],
            ["Hair Toffee",                      "Sugar","17",    "76.50",     "59.50",     "77.78%", "$3.50", "High-Margin Gem"],
            ["Fizzy Lifting Drinks",             "Other","21",    "78.75",     "47.25",     "60.00%", "$2.25", "Low-Vol Steady"],
            ["Laffy Taffy",                      "Sugar","27",    "53.73",     "33.48",     "62.31%", "$1.24", "Low-Vol Steady"],
            ["SweeTARTS",                        "Sugar","41",    "61.50",     "28.70",     "46.67%", "$0.70", "Low-Margin Tail"],
            ["Nerds",                            "Sugar","10",    "15.00",     "7.00",      "46.67%", "$0.70", "Low-Margin Tail"],
            ["Fun Dip",                          "Sugar","8",     "12.00",     "4.80",      "40.00%", "$0.60", "Low-Margin Tail"],
        ],
        [52, 12, 12, 20, 20, 14, 14, 30]
    )
    pdf.insert_figure(FIGURES / "fig1_product_profit_margin.png",
                      "Figure 1 -- Product Profit & Gross Margin Leaderboard")

    pdf.body(
        "Three strategic product clusters emerge immediately from this ranking. First, the five Wonka Bar "
        "variants form the Core Profit Engines, combining high velocity (6,755-8,267 units) with strong "
        "margins (64.92%-71.35%). Notably, Triple Dazzle Caramel leads in revenue ($28,485.00), while "
        "Scrumdiddlyumptious leads in gross profit ($19,357.50) due to its lower unit cost ($1.10 vs. $1.30). "
        "Lickable Wallpaper contributes $3,930.00 profit at $10.00/unit--the highest dollar profit per unit "
        "in the entire catalog--on 50.00% margin."
    )
    pdf.body(
        "Second, Kazookles represents the High-Sales/Margin-Trap Outlier: it generates $1,205.75 in sales "
        "(#7 overall--more than double Wonka Gum) yet costs $3.00 to manufacture against a $3.25 price, "
        "returning only $0.25/unit (7.69% gross margin) and $92.75 total profit while consuming $1,113.00 "
        "in manufacturing cost--the single largest cost-to-profit ratio in the portfolio."
    )
    pdf.body(
        "Third, the High-Margin Gems (Everlasting Gobstopper at 80.00%, Hair Toffee at 77.78%) rank #1 and "
        "#2 in margin efficiency, yet sold just 13 and 17 units respectively across two full years--representing "
        "the clearest near-term commercial opportunity in the portfolio."
    )

    pdf.h2("4.3  Division & Manufacturing Factory Performance")
    pdf.simple_table(
        ["Division", "SKUs", "Orders", "Units", "Sales ($)", "GP ($)", "Margin", "Vol pp", "Rev %", "Profit %"],
        [
            ["Chocolate", "5",  "8,205", "37,275", "131,692.90", "88,824.62", "67.45%", "0.24",  "92.88%", "95.06%"],
            ["Other",     "4",  "310",   "1,263",  "9,742.00",   "4,380.70",  "44.97%", "9.60",  "6.87%",  "4.69%"],
            ["Sugar",     "6",  "34",    "116",    "348.73",     "237.48",    "68.10%", "12.50", "0.25%",  "0.25%"],
        ],
        [22, 10, 14, 14, 26, 24, 14, 12, 14, 14]
    )
    pdf.insert_figure(FIGURES / "fig2_division_factory_performance.png",
                      "Figure 2 -- Division & Factory Revenue vs Profit Performance")

    pdf.body(
        "Chocolate produces a +2.17 pp positive profit-to-revenue gap, whereas Other suffers a -2.18 pp "
        "structural drag (contributing 6.87% of revenue but only 4.69% of gross profit) because Kazookles "
        "accounts for 12.4% of division revenue at 7.69% margin. Sugar ties up 40% of total SKU breadth "
        "(6 of 15 products) for just 0.25% of sales and profit."
    )
    pdf.body(
        "At the factory level, Lot's O' Nuts ($52,771.05 profit, 69.13% margin, 56.47% share) and "
        "Wicked Choccy's ($36,053.57 profit, 65.13% margin, 38.58% share) together generate 95.06% of "
        "company profit (Factory Profit HHI = 4,700). Conversely, The Other Factory blends down to an "
        "11.87% gross margin ($152.25 profit on $1,282.25 sales) because Kazookles comprises 371 of its "
        "388 shipped units."
    )

    pdf.h2("4.4  Mix-Driven Margin Volatility Over Time")
    pdf.insert_figure(FIGURES / "fig4_monthly_margin_volatility.png",
                      "Figure 4 -- Monthly Blended Gross Margin Trend by Division (2024-2025)")
    pdf.body(
        "Because SKU unit prices and costs never vary, portfolio monthly margin volatility is remarkably "
        "low (0.53 pp standard deviation, fluctuating smoothly between 64.54% in March 2024 and 66.75% "
        "in January 2025). By contrast, smaller divisions exhibit severe mix-driven volatility: Other "
        "swings across 9.60 pp monthly std dev--dropping as low as 14.29% in months dominated by Kazookles "
        "orders and recovering to 50.16% when Lickable Wallpaper and Wonka Gum lead. Sugar fluctuates "
        "across 12.50 pp monthly std dev (with 8 zero-order months in 2024-2025)."
    )

    pdf.h2("4.5  Cost Structure Diagnostics & Pareto Concentration")
    pdf.insert_figure(FIGURES / "fig3_cost_pareto_diagnostics.png",
                      "Figure 3 -- Cost-Sales Scatter & Pareto Profit Concentration")
    pdf.body(
        "Exactly 5 of 15 SKUs (33.3%) are required to surpass the 80% threshold for both revenue and "
        "profit--reaching 92.88% of cumulative revenue and 95.06% of cumulative profit. The top 4 alone "
        "reach 76.26% revenue and 77.30% profit. Division Profit HHI stands at 9,058 and Product Profit "
        "HHI at 1,831, signaling acute single-category and dual-factory vulnerability."
    )
    pdf.body(
        "Geographic concentration: The Pacific (32.63% profit share) and Atlantic (28.87%) regions drive "
        "over 61% of total profit. At the state level, California (1,686 orders / 19.72%, $27,917.40 sales), "
        "New York (942 orders, $15,541.03), and Texas (833 orders, $13,416.09) concentrate 40.48% of all "
        "order volume. Smaller markets such as Alberta (61.53% margin), New Hampshire (61.77%), Nevada "
        "(61.82%), Rhode Island (62.28%), and Alabama (62.52%) record the lowest blended margins--not from "
        "regional discounting, but because 10%-34% of their local sales stem from Kazookles and Lickable "
        "Wallpaper orders."
    )

    # ---- SECTION 5 ----
    pdf.h1("5.  Strategic Recommendations & Quantified Impact")
    pdf.h3("Recommendation 1 -- Immediate Repricing or Cost Renegotiation on Kazookles")
    pdf.body(
        "At $3.25 price and $3.00 cost (7.69% margin), Kazookles destroys capital efficiency. Raising "
        "unit price to $5.00 (achieving a 40.0% margin at constant 371-unit demand) increases SKU profit "
        "from $92.75 to $742.00 (+$649.25, +700%). Alternatively, renegotiating manufacturing cost at "
        "The Other Factory down from $3.00 to $1.625 restores a 50.0% margin (+$510.13 profit). If "
        "neither is commercially viable, discontinue or restrict Kazookles to bundled promotions."
    )
    pdf.h3("Recommendation 2 -- Rationalize or Bundle the Low-Velocity Sugar Tail")
    pdf.body(
        "Fun Dip, Nerds, and SweeTARTS account for 20% of catalog SKU count while generating just $40.50 "
        "in combined two-year gross profit (<0.05% of total profit) at 40%-47% margins. Consolidating them "
        "into multi-SKU variety packs or minimum-case B2B thresholds eliminates picking and inventory "
        "overhead at Sugar Shack."
    )
    pdf.h3("Recommendation 3 -- Aggressively Cross-Sell High-Margin Niche SKUs")
    pdf.body(
        "With 80.00% ($8.00/unit) and 77.78% ($3.50/unit) margins respectively, cross-selling Everlasting "
        "Gobstopper and Hair Toffee alongside high-volume Chocolate orders in top states (CA, NY, TX) "
        "offers immediate profit accretion and reduces single-division reliance."
    )
    pdf.h3("Recommendation 4 -- De-Risk Dual-Factory & Single-Division Dependency")
    pdf.body(
        "With 95.06% of gross profit tied to Chocolate across Lot's O' Nuts and Wicked Choccy's, supply "
        "disruption at either facility threatens enterprise earnings. Nassau Candy should establish secondary "
        "chocolate production qualification at Secret Factory and build safety-stock buffers ahead of Q4 "
        "seasonal peaks (September-December account for over 42% of annual volume)."
    )

    # ---- SECTION 6 ----
    pdf.h1("6.  Conclusion")
    pdf.body(
        "By integrating financial validation, product-level unit economics, factory footprint mapping, and "
        "Pareto dependency diagnostics, this analysis shifts Nassau Candy Distributor from reactive revenue "
        "tracking to margin-centric portfolio governance. The key takeaways are clear: the five Wonka Bar "
        "variants are the undisputed profit engines of the business, but their concentration in two factories "
        "and one division creates material operational risk; Kazookles must be repriced, renegotiated, or "
        "rationalized immediately; and the under-commercialized high-margin gems (Everlasting Gobstopper, "
        "Hair Toffee) represent low-hanging fruit for near-term profit accretion."
    )
    pdf.body(
        "Paired with the interactive Streamlit decision platform (app.py), pricing, procurement, and "
        "merchandising teams gain continuous, real-time visibility to eliminate cost-heavy margin leakage, "
        "rationalize underperforming SKUs, and scale high-margin growth across the 59-jurisdiction "
        "distribution network."
    )

    out = OUT_DIR / "Nassau_Candy_Research_Paper.pdf"
    pdf.output(str(out))
    print(f"[OK] Research Paper PDF -> {out}")
    return out


# ===========================================================================
# EXECUTIVE SUMMARY PDF
# ===========================================================================

def build_executive_summary() -> Path:
    pdf = NassauPDF(
        "Executive Summary: Product Line Profitability & Margin Performance Analysis",
        "Nassau Candy Distributor | Government & Stakeholder Brief | November 2026"
    )
    pdf.cover_page()

    pdf.add_page()
    pdf.h1("1.  Strategic Overview")
    pdf.body(
        "Volume-driven wholesale distribution can conceal structural margin erosion. Evaluating 10,194 "
        "verified transactions reveals that Nassau Candy operates a highly profitable core business "
        "(65.91% blended gross margin, $2.42 average profit per unit) paired with acute portfolio "
        "concentration risk and localized cost-structure leakage."
    )
    pdf.body(
        "While year-over-year sales expanded +44.6% and gross profit grew +44.9% between 2024 and 2025, "
        "nearly all earnings rely on a narrow five-product segment across two factories--while secondary "
        "product lines suffer extreme cost pressure and fragmented order density."
    )
    pdf.ln(2)
    pdf.kpi_box([
        ("Total Sales",    "$141,783.63"),
        ("Gross Profit",   "$93,442.80"),
        ("Blended Margin", "65.91%"),
        ("YoY Sales",      "+44.6%"),
        ("YoY Profit",     "+44.9%"),
    ])
    pdf.ln(3)

    pdf.h1("2.  Critical Findings at a Glance")
    pdf.simple_table(
        ["Strategic Dimension", "Observed Metric", "Business Implication"],
        [
            ["Extreme Pareto Concentration",
             "5 of 15 SKUs drive 92.88% revenue & 95.06% profit (HHI = 9,058)",
             "Exposed to single-category demand or supply shocks."],
            ["Primary Margin Trap (Kazookles)",
             "$1,205.75 sales but only $92.75 profit (7.69% margin, 92.3% cost ratio)",
             "Drags The Other Factory to 11.87% blended margin."],
            ["Untapped Margin Leaders",
             "Everlasting Gobstopper (80.0%) & Hair Toffee (77.8%) -- only 30 units sold",
             "Highest-margin SKUs severely under-commercialized."],
            ["Sugar Division Scale Gap",
             "40% of SKUs deliver just 0.25% of sales ($348.73) & $237.48 profit",
             "12.50 pp monthly margin volatility. Excessive complexity."],
            ["Geographic & Factory Exposure",
             "CA/NY/TX = 40.48% of orders; 2 plants produce 95.06% of profit",
             "Single-node disruption poses systemic fulfillment risk."],
        ],
        [52, 65, 57]
    )

    pdf.h1("3.  Stakeholder & Regional Economic Considerations")
    pdf.body(
        "For public-sector, workforce, and regional logistics stakeholders evaluating wholesale food-"
        "manufacturing resilience:"
    )
    pdf.bullet(
        "Manufacturing Employment & Plant Utilization: Production value is heavily skewed toward two "
        "confectionery hubs (Lot's O' Nuts at $76,340.15 output and Wicked Choccy's at $55,352.75), "
        "whereas Sugar Shack ($220.98 gross profit) and The Other Factory ($152.25 gross profit) operate "
        "far below efficient economic scale."
    )
    pdf.bullet(
        "High-Density Corridor Pressure: Nearly 40.5% of wholesale shipments terminate in California "
        "(1,686 orders), New York (942 orders), and Texas (833 orders), underscoring the importance of "
        "multi-node regional warehousing to mitigate freight congestion and cold-chain spoilage during "
        "Q4 peak demand."
    )
    pdf.bullet(
        "Data Governance Hygiene: Automated auditing uncovered 449 stripped leading zeroes on East Coast "
        "U.S. ZIP codes and a SKU-division misalignment on OTH-FIZ-56000 (Fizzy Lifting Drinks), "
        "reinforcing the need for standardized ERP master-data validation across multi-state distribution "
        "reporting."
    )

    pdf.h1("4.  Recommended 90-Day Action Plan")
    pdf.h3("Action 1 -- Reprice or Renegotiate Kazookles Immediately")
    pdf.body(
        "Raise B2B wholesale pricing from $3.25 to $5.00 (+$649.25 profit at current volume, reaching "
        "40% margin) or reduce factory unit cost to $1.625 (+$510.13 profit); otherwise initiate "
        "phase-out review. Impact: immediate +700% SKU profit improvement."
    )
    pdf.h3("Action 2 -- Rationalize Low-Return Tail SKUs")
    pdf.body(
        "Bundle Fun Dip (40.0% margin, $4.80 profit), Nerds (46.7%, $7.00), and SweeTARTS (46.7%, "
        "$28.70) into variety packs or establish minimum order quantities to eliminate low-margin "
        "picking overhead at Sugar Shack."
    )
    pdf.h3("Action 3 -- Launch High-Margin Cross-Sell Campaigns")
    pdf.body(
        "Pair Everlasting Gobstopper (80.0% margin) and Hair Toffee (77.8% margin) with flagship "
        "Wonka Bar orders across California, New York, and Texas accounts for immediate profit accretion."
    )
    pdf.h3("Action 4 -- Establish Multi-Plant Contingency & Live Margin Monitoring")
    pdf.body(
        "Qualify backup chocolate production capacity at Secret Factory to reduce dual-plant dependency, "
        "and deploy the Streamlit Margin Analytics Dashboard (app.py) for continuous threshold alerting "
        "across all 59 distribution jurisdictions."
    )

    out = OUT_DIR / "Nassau_Candy_Executive_Summary.pdf"
    pdf.output(str(out))
    print(f"[OK] Executive Summary PDF -> {out}")
    return out


# ===========================================================================
# Entry point
# ===========================================================================

if __name__ == "__main__":
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    r = build_research_paper()
    e = build_executive_summary()
    print("\nDone! Files written:")
    print(f"  {r}")
    print(f"  {e}")
