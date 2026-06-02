"""
etl/extract.py
Extract stage: reads raw CSV data and returns a DataFrame.
"""

import pandas as pd
import logging
import os

logger = logging.getLogger(__name__)


def extract_from_csv(filepath: str) -> pd.DataFrame:
    """
    Reads raw sales CSV file into a Pandas DataFrame.

    Args:
        filepath: Path to the CSV file.

    Returns:
        Raw DataFrame with all columns as-is.

    Raises:
        FileNotFoundError: If the file does not exist.
        ValueError: If the file is empty.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Data file not found: {filepath}")

    logger.info(f"📥 Extracting data from: {filepath}")
    df = pd.read_csv(filepath)

    if df.empty:
        raise ValueError(f"CSV file is empty: {filepath}")

    logger.info(f"✅ Extracted {len(df)} records with columns: {list(df.columns)}")
    return df
