"""Data loading, cleaning, validation, and factory-mapping utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

DEFAULT_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "nassau_candy_sales.csv"

FACTORY_COORDINATES: dict[str, tuple[float, float]] = {
    "Lot's O' Nuts": (32.881893, -111.768036),
    "Wicked Choccy's": (32.076176, -81.088371),
    "Sugar Shack": (48.119140, -96.181150),
    "Secret Factory": (41.446333, -90.565487),
    "The Other Factory": (35.117500, -89.971107),
}

# Canonical product catalog aligned to the Products & Factories Correlation specification.
PRODUCT_CATALOG: dict[str, dict[str, str]] = {
    "Wonka Bar - Nutty Crunch Surprise": {
        "clean_name": "Wonka Bar - Nutty Crunch Surprise",
        "std_division": "Chocolate",
        "factory": "Lot's O' Nuts",
    },
    "Wonka Bar - Fudge Mallows": {
        "clean_name": "Wonka Bar - Fudge Mallows",
        "std_division": "Chocolate",
        "factory": "Lot's O' Nuts",
    },
    "Wonka Bar -Scrumdiddlyumptious": {
        "clean_name": "Wonka Bar - Scrumdiddlyumptious",
        "std_division": "Chocolate",
        "factory": "Lot's O' Nuts",
    },
    "Wonka Bar - Milk Chocolate": {
        "clean_name": "Wonka Bar - Milk Chocolate",
        "std_division": "Chocolate",
        "factory": "Wicked Choccy's",
    },
    "Wonka Bar - Triple Dazzle Caramel": {
        "clean_name": "Wonka Bar - Triple Dazzle Caramel",
        "std_division": "Chocolate",
        "factory": "Wicked Choccy's",
    },
    "Laffy Taffy": {
        "clean_name": "Laffy Taffy",
        "std_division": "Sugar",
        "factory": "Sugar Shack",
    },
    "SweeTARTS": {
        "clean_name": "SweeTARTS",
        "std_division": "Sugar",
        "factory": "Sugar Shack",
    },
    "Nerds": {
        "clean_name": "Nerds",
        "std_division": "Sugar",
        "factory": "Sugar Shack",
    },
    "Fun Dip": {
        "clean_name": "Fun Dip",
        "std_division": "Sugar",
        "factory": "Sugar Shack",
    },
    "Fizzy Lifting Drinks": {
        "clean_name": "Fizzy Lifting Drinks",
        "std_division": "Other",
        "factory": "Sugar Shack",
    },
    "Everlasting Gobstopper": {
        "clean_name": "Everlasting Gobstopper",
        "std_division": "Sugar",
        "factory": "Secret Factory",
    },
    "Hair Toffee": {
        "clean_name": "Hair Toffee",
        "std_division": "Sugar",
        "factory": "The Other Factory",
    },
    "Lickable Wallpaper": {
        "clean_name": "Lickable Wallpaper",
        "std_division": "Other",
        "factory": "Secret Factory",
    },
    "Wonka Gum": {
        "clean_name": "Wonka Gum",
        "std_division": "Other",
        "factory": "Secret Factory",
    },
    "Kazookles": {
        "clean_name": "Kazookles",
        "std_division": "Other",
        "factory": "The Other Factory",
    },
}


def _standardize_postal_code(code: Any, country: str) -> str:
    """Restore leading zeroes stripped from 4-digit US numeric ZIP codes."""
    text = str(code).strip()
    if country == "United States" and text.isdigit() and len(text) == 4:
        return text.zfill(5)
    return text


def load_and_clean_data(
    csv_path: str | Path | None = None,
    standardize_labels: bool = True,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Load, validate, clean, and enrich the Nassau Candy order dataset.

    Args:
        csv_path: Path to the CSV file. Defaults to data/nassau_candy_sales.csv.
        standardize_labels: When True, fixes product hyphen spacing
            ('Wonka Bar -Scrumdiddlyumptious') and aligns OTH-FIZ-56000
            ('Fizzy Lifting Drinks') to the 'Other' division per specification.

    Returns:
        Tuple of (cleaned DataFrame, audit summary dictionary).
    """
    path = Path(csv_path) if csv_path is not None else DEFAULT_DATA_PATH
    raw_df = pd.read_csv(path, dtype={"Postal Code": str, "Customer ID": str})
    rows_raw = len(raw_df)

    df = raw_df.copy()
    text_cols = [
        "Order ID",
        "Ship Mode",
        "Country/Region",
        "City",
        "State/Province",
        "Postal Code",
        "Division",
        "Region",
        "Product ID",
        "Product Name",
    ]
    for col in text_cols:
        df[col] = df[col].astype(str).str.strip()

    # Coerce numeric financials & units before validation.
    for col in ["Sales", "Units", "Gross Profit", "Cost"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    missing_before = int(df[["Sales", "Units", "Gross Profit", "Cost", "Order Date", "Product Name", "Division"]].isna().sum().sum())

    # Parse dates cleanly (dataset uses DD-MM-YYYY format).
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%d-%m-%Y", errors="coerce")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%d-%m-%Y", errors="coerce")

    # Validate financial & unit integrity.
    zero_or_neg_sales = int((df["Sales"] <= 0).sum())
    zero_or_neg_cost = int((df["Cost"] <= 0).sum())
    invalid_units = int((df["Units"].isna() | (df["Units"] <= 0)).sum())
    profit_mismatch = int(((df["Sales"] - df["Cost"] - df["Gross Profit"]).abs() > 0.01).sum())

    valid_mask = (
        df["Sales"].gt(0)
        & df["Cost"].gt(0)
        & df["Units"].gt(0)
        & df["Gross Profit"].notna()
        & df["Order Date"].notna()
        & ((df["Sales"] - df["Cost"] - df["Gross Profit"]).abs() <= 0.01)
    )
    df = df.loc[valid_mask].copy()
    rows_clean = len(df)

    # Preserve raw labels for audit comparison.
    df["Product Name Raw"] = df["Product Name"]
    df["Division Raw"] = df["Division"]

    # Track and standardize postal codes (leading zero loss on 4-digit US ZIPs).
    us_4digit_fixed = int(((df["Country/Region"] == "United States") & (df["Postal Code"].str.len() == 4)).sum())
    df["Postal Code"] = [
        _standardize_postal_code(code, country)
        for code, country in zip(df["Postal Code"], df["Country/Region"])
    ]

    # Map factory & coordinates using canonical Product Name Raw.
    df["Factory"] = df["Product Name Raw"].map(
        lambda name: PRODUCT_CATALOG.get(name, {}).get("factory", "Unmapped")
    )
    df["Factory Lat"] = df["Factory"].map(lambda f: FACTORY_COORDINATES.get(f, (np.nan, np.nan))[0])
    df["Factory Lon"] = df["Factory"].map(lambda f: FACTORY_COORDINATES.get(f, (np.nan, np.nan))[1])

    # Count label discrepancies prior to standardization.
    spacing_issues = int((df["Product Name Raw"] == "Wonka Bar -Scrumdiddlyumptious").sum())
    fizzy_mismatch_rows = int(
        ((df["Product ID"] == "OTH-FIZ-56000") & (df["Division Raw"] != "Other")).sum()
    )

    if standardize_labels:
        df["Product Name"] = df["Product Name Raw"].map(
            lambda name: PRODUCT_CATALOG.get(name, {}).get("clean_name", name)
        )
        df["Division"] = df["Product Name Raw"].map(
            lambda name: PRODUCT_CATALOG.get(name, {}).get("std_division", "Other")
        )

    # Core derived row-level metrics.
    df["Base Order ID"] = df["Order ID"].str.slice(0, 14)
    df["Unit Price"] = df["Sales"] / df["Units"]
    df["Unit Cost"] = df["Cost"] / df["Units"]
    df["Profit per Unit"] = df["Gross Profit"] / df["Units"]
    df["Gross Margin (%)"] = (df["Gross Profit"] / df["Sales"]) * 100.0
    df["Cost Ratio (%)"] = (df["Cost"] / df["Sales"]) * 100.0
    df["Order Year"] = df["Order Date"].dt.year
    df["Order Month"] = df["Order Date"].dt.to_period("M").astype(str)
    df["Order Quarter"] = df["Order Date"].dt.to_period("Q").astype(str)
    df["Ship Lead Days"] = (df["Ship Date"] - df["Order Date"]).dt.days

    audit_summary: dict[str, Any] = {
        "rows_raw": rows_raw,
        "rows_clean": rows_clean,
        "rows_dropped": rows_raw - rows_clean,
        "missing_fields_detected": missing_before,
        "zero_or_neg_sales": zero_or_neg_sales,
        "zero_or_neg_cost": zero_or_neg_cost,
        "invalid_units": invalid_units,
        "profit_identity_mismatches": profit_mismatch,
        "max_profit_identity_diff": float((raw_df["Sales"] - raw_df["Cost"] - raw_df["Gross Profit"]).abs().max()),
        "us_4digit_zip_padded": us_4digit_fixed,
        "spacing_labels_standardized": spacing_issues,
        "division_mismatch_oth_fiz_rows": fizzy_mismatch_rows,
        "labels_standardized": standardize_labels,
        "order_date_min": df["Order Date"].min().strftime("%Y-%m-%d"),
        "order_date_max": df["Order Date"].max().strftime("%Y-%m-%d"),
        "ship_date_min": df["Ship Date"].min().strftime("%Y-%m-%d"),
        "ship_date_max": df["Ship Date"].max().strftime("%Y-%m-%d"),
        "ship_lead_days_min": int(df["Ship Lead Days"].min()),
        "ship_lead_days_max": int(df["Ship Lead Days"].max()),
        "unmapped_factory_rows": int((df["Factory"] == "Unmapped").sum()),
    }
    return df, audit_summary
