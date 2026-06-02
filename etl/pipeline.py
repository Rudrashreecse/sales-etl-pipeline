"""
etl/pipeline.py
Orchestrates the full ETL pipeline: Extract → Transform → Load.
"""

import logging
import os
from datetime import datetime

from etl.extract   import extract_from_csv
from etl.transform import transform
from etl.load      import Loader

# ── Logging Setup ────────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s - %(message)s",
    handlers=[
        logging.FileHandler("logs/etl_pipeline.log"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger(__name__)

RAW_DATA_PATH       = "data/raw/sales_data.csv"
REJECTED_DATA_PATH  = "data/processed/rejected_records.csv"


def run_pipeline():
    """
    Runs the complete ETL pipeline.

    Steps:
        1. EXTRACT  – Read CSV from data/raw/
        2. TRANSFORM – Clean, validate, enrich data
        3. LOAD     – Write to MySQL (dimensions + fact table)
        4. AUDIT    – Log results to etl_audit_log table
    """
    run_id = f"RUN_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    logger.info(f"{'='*60}")
    logger.info(f"  🚀 ETL Pipeline Started | {run_id}")
    logger.info(f"{'='*60}")

    loader = Loader()

    # ── STAGE 1: EXTRACT ─────────────────────────────────────────
    try:
        raw_df = extract_from_csv(RAW_DATA_PATH)
        loader.log_audit(run_id, "EXTRACT", len(raw_df), len(raw_df), 0, "SUCCESS")
    except Exception as e:
        logger.error(f"❌ EXTRACT failed: {e}")
        loader.log_audit(run_id, "EXTRACT", 0, 0, 0, "FAILED", str(e))
        return

    # ── STAGE 2: TRANSFORM ───────────────────────────────────────
    try:
        result = transform(raw_df)
        clean_df    = result.clean_df
        rejected_df = result.rejected_df
        stats       = result.stats

        # Save rejected records for review
        os.makedirs("data/processed", exist_ok=True)
        if not rejected_df.empty:
            rejected_df.to_csv(REJECTED_DATA_PATH, index=False)
            logger.warning(f"⚠️  {len(rejected_df)} rejected records saved to {REJECTED_DATA_PATH}")

        loader.log_audit(
            run_id, "TRANSFORM",
            stats["input_records"], stats["clean_records"],
            stats["rejected_records"], "SUCCESS",
            f"Rejection rate: {stats['rejection_rate']}"
        )
    except Exception as e:
        logger.error(f"❌ TRANSFORM failed: {e}")
        loader.log_audit(run_id, "TRANSFORM", len(raw_df), 0, 0, "FAILED", str(e))
        return

    # ── STAGE 3: LOAD ────────────────────────────────────────────
    try:
        dimension_maps = loader.load_dimensions(clean_df)
        inserted       = loader.load_facts(clean_df, dimension_maps)

        loader.log_audit(
            run_id, "LOAD",
            len(clean_df), inserted,
            len(clean_df) - inserted, "SUCCESS",
            f"{inserted} new rows inserted into fact_sales"
        )
    except Exception as e:
        logger.error(f"❌ LOAD failed: {e}")
        loader.log_audit(run_id, "LOAD", len(clean_df), 0, 0, "FAILED", str(e))
        return

    logger.info(f"{'='*60}")
    logger.info(f"  ✅ ETL Pipeline Completed Successfully | {run_id}")
    logger.info(f"     Input: {stats['input_records']}  |  Loaded: {inserted}  |  Rejected: {stats['rejected_records']}")
    logger.info(f"{'='*60}")


if __name__ == "__main__":
    run_pipeline()
