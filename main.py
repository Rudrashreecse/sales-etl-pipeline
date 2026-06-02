"""
main.py
Main entry point for the Sales ETL Pipeline project.

Usage:
    python main.py etl        – Run ETL pipeline only
    python main.py report     – Generate analytics reports
    python main.py dashboard  – Generate charts
    python main.py all        – Run everything (default)
"""

import sys
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
)
logger = logging.getLogger(__name__)


def run_etl():
    from etl.pipeline import run_pipeline
    logger.info("▶ Running ETL Pipeline...")
    run_pipeline()


def run_reports():
    from reports.analytics import SalesAnalytics
    logger.info("▶ Generating Analytics Reports...")
    analytics = SalesAnalytics()
    analytics.run_all()


def run_dashboard():
    from dashboard.visualize import generate_all_charts
    logger.info("▶ Generating Dashboard Charts...")
    generate_all_charts()


if __name__ == "__main__":
    mode = sys.argv[1].lower() if len(sys.argv) > 1 else "all"

    if mode == "etl":
        run_etl()
    elif mode == "report":
        run_reports()
    elif mode == "dashboard":
        run_dashboard()
    elif mode == "all":
        run_etl()
        run_reports()
        run_dashboard()
    else:
        print("Usage: python main.py [etl | report | dashboard | all]")
        sys.exit(1)
