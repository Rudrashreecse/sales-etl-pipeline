"""
tests/test_transform.py
Unit tests for the ETL Transform stage.
Run with: pytest tests/
"""

import pytest
import pandas as pd
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from etl.transform import transform, _validate_email


# ── Helper: Build a valid base DataFrame ────────────────────────
def make_df(overrides: dict = None) -> pd.DataFrame:
    base = {
        "order_id":       [1001],
        "customer_name":  ["Test User"],
        "customer_email": ["test@example.com"],
        "product":        ["Laptop"],
        "category":       ["Electronics"],
        "quantity":       [2],
        "unit_price":     [50000],
        "order_date":     ["2024-01-15"],
        "region":         ["North"],
        "salesperson":    ["Ravi Kumar"],
        "status":         ["Completed"],
    }
    if overrides:
        base.update(overrides)
    return pd.DataFrame(base)


# ── Email validation ─────────────────────────────────────────────
class TestEmailValidation:
    def test_valid_email(self):
        assert _validate_email("user@example.com") is True

    def test_valid_email_with_dot(self):
        assert _validate_email("first.last@domain.org") is True

    def test_invalid_no_at(self):
        assert _validate_email("invalidemail.com") is False

    def test_invalid_no_domain(self):
        assert _validate_email("user@") is False

    def test_invalid_empty(self):
        assert _validate_email("") is False

    def test_invalid_none(self):
        assert _validate_email(None) is False


# ── Transform: clean data passes through ─────────────────────────
class TestTransformCleanData:
    def test_clean_row_passes(self):
        df = make_df()
        result = transform(df)
        assert len(result.clean_df) == 1
        assert len(result.rejected_df) == 0

    def test_total_amount_calculated(self):
        df = make_df({"quantity": [3], "unit_price": [10000]})
        result = transform(df)
        assert result.clean_df.iloc[0]["total_amount"] == 30000.0

    def test_order_date_parsed(self):
        df = make_df()
        result = transform(df)
        assert pd.api.types.is_datetime64_any_dtype(result.clean_df["order_date"])

    def test_order_month_added(self):
        df = make_df({"order_date": ["2024-03-15"]})
        result = transform(df)
        assert result.clean_df.iloc[0]["order_month"] == "2024-03"


# ── Transform: rejection rules ───────────────────────────────────
class TestTransformRejections:
    def test_rejects_invalid_email(self):
        df = make_df({"customer_email": ["not-an-email"]})
        result = transform(df)
        assert len(result.clean_df) == 0
        assert len(result.rejected_df) == 1

    def test_rejects_negative_quantity(self):
        df = make_df({"quantity": [-5]})
        result = transform(df)
        assert len(result.clean_df) == 0

    def test_rejects_zero_quantity(self):
        df = make_df({"quantity": [0]})
        result = transform(df)
        assert len(result.clean_df) == 0

    def test_rejects_missing_customer_name(self):
        df = make_df({"customer_name": [""]})
        result = transform(df)
        assert len(result.clean_df) == 0

    def test_rejects_duplicate_order_id(self):
        df = pd.concat([make_df(), make_df()], ignore_index=True)
        result = transform(df)
        assert len(result.clean_df) == 1  # Only first kept
        assert len(result.rejected_df) == 1

    def test_rejects_invalid_status(self):
        df = make_df({"status": ["Unknown"]})
        result = transform(df)
        assert len(result.clean_df) == 0

    def test_rejects_invalid_date(self):
        df = make_df({"order_date": ["not-a-date"]})
        result = transform(df)
        assert len(result.clean_df) == 0


# ── Transform: data filling ──────────────────────────────────────
class TestTransformFilling:
    def test_fills_missing_unit_price_with_median(self):
        df = pd.DataFrame({
            "order_id":       [1001, 1002, 1003],
            "customer_name":  ["A", "B", "C"],
            "customer_email": ["a@x.com", "b@x.com", "c@x.com"],
            "product":        ["Laptop", "Laptop", "Laptop"],
            "category":       ["Electronics", "Electronics", "Electronics"],
            "quantity":       [1, 1, 1],
            "unit_price":     [40000, None, 60000],   # median = 50000
            "order_date":     ["2024-01-01", "2024-01-02", "2024-01-03"],
            "region":         ["North", "North", "North"],
            "salesperson":    ["A", "A", "A"],
            "status":         ["Completed", "Completed", "Completed"],
        })
        result = transform(df)
        # row with None should be filled with median of [40000, 60000] = 50000
        filled_row = result.clean_df[result.clean_df["order_id"] == 1002]
        assert not filled_row.empty
        assert filled_row.iloc[0]["unit_price"] == 50000.0


# ── Transform: stats ─────────────────────────────────────────────
class TestTransformStats:
    def test_stats_keys_present(self):
        df = make_df()
        result = transform(df)
        assert "input_records" in result.stats
        assert "clean_records" in result.stats
        assert "rejected_records" in result.stats
        assert "rejection_rate" in result.stats

    def test_stats_correct_count(self):
        df = make_df()
        result = transform(df)
        assert result.stats["input_records"] == 1
        assert result.stats["clean_records"] == 1
        assert result.stats["rejected_records"] == 0
