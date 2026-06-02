"""
tests/test_extract.py
Unit tests for the ETL Extract stage.
"""

import pytest
import pandas as pd
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from etl.extract import extract_from_csv


class TestExtract:
    def test_valid_csv_returns_dataframe(self, tmp_path):
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("order_id,customer_name\n1,Alice\n2,Bob\n")
        df = extract_from_csv(str(csv_file))
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 2

    def test_correct_columns_extracted(self, tmp_path):
        csv_file = tmp_path / "test.csv"
        csv_file.write_text("order_id,customer_name\n1,Alice\n")
        df = extract_from_csv(str(csv_file))
        assert "order_id" in df.columns
        assert "customer_name" in df.columns

    def test_missing_file_raises_error(self):
        with pytest.raises(FileNotFoundError):
            extract_from_csv("non_existent_file.csv")

    def test_empty_csv_raises_error(self, tmp_path):
        csv_file = tmp_path / "empty.csv"
        csv_file.write_text("")
        with pytest.raises(ValueError):
            extract_from_csv(str(csv_file))

    def test_actual_sample_file_loads(self):
        """Integration: ensures the project's sample CSV loads correctly."""
        path = "data/raw/sales_data.csv"
        if os.path.exists(path):
            df = extract_from_csv(path)
            assert len(df) > 0
            assert "order_id" in df.columns
