"""
etl/transform.py
Transform stage: cleans, validates, and enriches raw sales data.
"""

import pandas as pd
import re
import logging

logger = logging.getLogger(__name__)

REQUIRED_COLUMNS = [
    "order_id", "customer_name", "customer_email",
    "product", "category", "quantity", "unit_price",
    "order_date", "region", "salesperson", "status"
]

VALID_STATUSES = {"Completed", "Cancelled", "Pending"}


class TransformResult:
    """Holds the results of the transformation stage."""
    def __init__(self, clean_df: pd.DataFrame, rejected_df: pd.DataFrame, stats: dict):
        self.clean_df    = clean_df
        self.rejected_df = rejected_df
        self.stats       = stats


def _validate_email(email: str) -> bool:
    """Returns True if email matches standard format."""
    if not isinstance(email, str):
        return False
    pattern = r'^[\w\.-]+@[\w\.-]+\.\w{2,}$'
    return bool(re.match(pattern, email.strip()))


def _validate_columns(df: pd.DataFrame) -> None:
    """Raises ValueError if required columns are missing."""
    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {missing}")


def transform(df: pd.DataFrame) -> TransformResult:
    """
    Applies all cleaning and validation rules to the raw DataFrame.

    Rules applied:
      1. Check for required columns
      2. Drop duplicate order_ids
      3. Strip whitespace from string fields
      4. Drop rows with missing customer_name or order_id
      5. Validate email format
      6. Validate quantity > 0
      7. Validate unit_price > 0 (fill missing with median)
      8. Parse order_date to datetime
      9. Standardize status values
      10. Add derived columns: total_amount, order_month, order_year

    Returns:
        TransformResult with clean data, rejected rows, and stats.
    """
    logger.info("🔄 Starting transformation...")
    _validate_columns(df)

    original_count = len(df)
    rejected_rows  = []

    # ── 1. Strip whitespace ──────────────────────────────────────
    str_cols = df.select_dtypes(include="object").columns
    df[str_cols] = df[str_cols].apply(lambda col: col.str.strip())

    # ── 2. Duplicate order_ids ───────────────────────────────────
    dupes = df[df.duplicated("order_id", keep="first")].copy()
    dupes["reject_reason"] = "Duplicate order_id"
    rejected_rows.append(dupes)
    df = df.drop_duplicates("order_id", keep="first")

    # ── 3. Missing order_id or customer_name ────────────────────
    missing_key = df[df["order_id"].isna() | df["customer_name"].isna() | (df["customer_name"] == "")].copy()
    missing_key["reject_reason"] = "Missing order_id or customer_name"
    rejected_rows.append(missing_key)
    df = df.dropna(subset=["order_id", "customer_name"])
    df = df[df["customer_name"] != ""]

    # ── 4. Invalid email ─────────────────────────────────────────
    invalid_email = df[~df["customer_email"].apply(_validate_email)].copy()
    invalid_email["reject_reason"] = "Invalid email format"
    rejected_rows.append(invalid_email)
    df = df[df["customer_email"].apply(_validate_email)]

    # ── 5. Convert numeric columns ───────────────────────────────
    df["quantity"]   = pd.to_numeric(df["quantity"],   errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")

    # ── 6. Invalid quantity ──────────────────────────────────────
    invalid_qty = df[df["quantity"].isna() | (df["quantity"] <= 0)].copy()
    invalid_qty["reject_reason"] = "Invalid quantity (must be > 0)"
    rejected_rows.append(invalid_qty)
    df = df[df["quantity"].notna() & (df["quantity"] > 0)]

    # ── 7. Missing unit_price → fill with category median ────────
    median_prices = df.groupby("category")["unit_price"].transform("median")
    missing_price_mask = df["unit_price"].isna()
    df.loc[missing_price_mask, "unit_price"] = median_prices[missing_price_mask]
    if missing_price_mask.sum() > 0:
        logger.warning(f"⚠️  Filled {missing_price_mask.sum()} missing unit_price with category median.")

    # ── 8. Parse dates ───────────────────────────────────────────
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    invalid_date = df[df["order_date"].isna()].copy()
    invalid_date["reject_reason"] = "Invalid or unparseable order_date"
    rejected_rows.append(invalid_date)
    df = df.dropna(subset=["order_date"])

    # ── 9. Standardize status ────────────────────────────────────
    df["status"] = df["status"].str.capitalize()
    invalid_status = df[~df["status"].isin(VALID_STATUSES)].copy()
    invalid_status["reject_reason"] = f"Invalid status (allowed: {VALID_STATUSES})"
    rejected_rows.append(invalid_status)
    df = df[df["status"].isin(VALID_STATUSES)]

    # ── 10. Derived columns ──────────────────────────────────────
    df["quantity"]     = df["quantity"].astype(int)
    df["total_amount"] = (df["quantity"] * df["unit_price"]).round(2)
    df["order_month"]  = df["order_date"].dt.to_period("M").astype(str)
    df["order_year"]   = df["order_date"].dt.year

    # ── Build rejected DataFrame ─────────────────────────────────
    rejected_df = pd.concat([r for r in rejected_rows if not r.empty], ignore_index=True)

    stats = {
        "input_records":    original_count,
        "clean_records":    len(df),
        "rejected_records": len(rejected_df),
        "rejection_rate":   f"{len(rejected_df)/original_count*100:.1f}%",
    }

    logger.info(f"✅ Transform complete: {stats}")
    return TransformResult(clean_df=df, rejected_df=rejected_df, stats=stats)
