"""
reports/analytics.py
Generates analytical reports from the data warehouse using SQL.
Outputs results as Pandas DataFrames and saves to CSV.
"""

import pandas as pd
import os
import logging
from database.db_connection import DatabaseConnection

logger = logging.getLogger(__name__)
OUTPUT_DIR = "reports/output"


def _to_df(rows: list) -> pd.DataFrame:
    return pd.DataFrame(rows) if rows else pd.DataFrame()


class SalesAnalytics:
    def __init__(self):
        self.db = DatabaseConnection()
        os.makedirs(OUTPUT_DIR, exist_ok=True)

    # ── 1. Total Revenue Summary ──────────────────────────────────
    def revenue_summary(self) -> pd.DataFrame:
        """Overall KPIs: total orders, revenue, average order value."""
        sql = """
            SELECT
                COUNT(sale_id)          AS total_orders,
                SUM(total_amount)       AS total_revenue,
                AVG(total_amount)       AS avg_order_value,
                SUM(quantity)           AS total_units_sold,
                SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders
            FROM fact_sales;
        """
        df = _to_df(self.db.execute_query(sql))
        logger.info("📊 Revenue summary generated.")
        return df

    # ── 2. Monthly Revenue Trend ──────────────────────────────────
    def monthly_revenue(self) -> pd.DataFrame:
        """Revenue grouped by month – ideal for a line chart."""
        sql = """
            SELECT
                DATE_FORMAT(order_date, '%Y-%m')    AS month,
                COUNT(sale_id)                      AS orders,
                SUM(total_amount)                   AS revenue,
                SUM(quantity)                       AS units_sold
            FROM fact_sales
            WHERE status = 'Completed'
            GROUP BY month
            ORDER BY month;
        """
        df = _to_df(self.db.execute_query(sql))
        df.to_csv(f"{OUTPUT_DIR}/monthly_revenue.csv", index=False)
        logger.info("📊 Monthly revenue report saved.")
        return df

    # ── 3. Revenue by Region ──────────────────────────────────────
    def revenue_by_region(self) -> pd.DataFrame:
        """Revenue and order count per region."""
        sql = """
            SELECT
                dr.region_name,
                COUNT(fs.sale_id)       AS total_orders,
                SUM(fs.total_amount)    AS total_revenue,
                AVG(fs.total_amount)    AS avg_order_value
            FROM fact_sales fs
            JOIN dim_regions dr ON fs.region_id = dr.region_id
            WHERE fs.status = 'Completed'
            GROUP BY dr.region_name
            ORDER BY total_revenue DESC;
        """
        df = _to_df(self.db.execute_query(sql))
        df.to_csv(f"{OUTPUT_DIR}/revenue_by_region.csv", index=False)
        logger.info("📊 Revenue by region report saved.")
        return df

    # ── 4. Top Products ───────────────────────────────────────────
    def top_products(self, limit: int = 10) -> pd.DataFrame:
        """Best-selling products by revenue."""
        sql = """
            SELECT
                dp.product_name,
                dp.category,
                SUM(fs.quantity)                    AS units_sold,
                SUM(fs.total_amount)                AS total_revenue,
                COUNT(DISTINCT fs.customer_id)      AS unique_customers
            FROM fact_sales fs
            JOIN dim_products dp ON fs.product_id = dp.product_id
            WHERE fs.status = 'Completed'
            GROUP BY dp.product_name, dp.category
            ORDER BY total_revenue DESC
            LIMIT %s;
        """
        df = _to_df(self.db.execute_query(sql, (limit,)))
        df.to_csv(f"{OUTPUT_DIR}/top_products.csv", index=False)
        logger.info(f"📊 Top {limit} products report saved.")
        return df

    # ── 5. Salesperson Leaderboard ────────────────────────────────
    def salesperson_leaderboard(self) -> pd.DataFrame:
        """Ranks salespersons by revenue with cancellation rate."""
        sql = """
            SELECT
                ds.salesperson_name,
                COUNT(fs.sale_id)                                       AS total_orders,
                SUM(fs.total_amount)                                    AS total_revenue,
                AVG(fs.total_amount)                                    AS avg_deal_size,
                SUM(CASE WHEN fs.status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled,
                ROUND(
                    SUM(CASE WHEN fs.status = 'Cancelled' THEN 1 ELSE 0 END)
                    / COUNT(fs.sale_id) * 100, 1
                )                                                       AS cancellation_rate_pct,
                RANK() OVER (ORDER BY SUM(fs.total_amount) DESC)        AS revenue_rank
            FROM fact_sales fs
            JOIN dim_salespersons ds ON fs.salesperson_id = ds.salesperson_id
            GROUP BY ds.salesperson_name
            ORDER BY total_revenue DESC;
        """
        df = _to_df(self.db.execute_query(sql))
        df.to_csv(f"{OUTPUT_DIR}/salesperson_leaderboard.csv", index=False)
        logger.info("📊 Salesperson leaderboard saved.")
        return df

    # ── 6. Category Revenue Breakdown ────────────────────────────
    def category_breakdown(self) -> pd.DataFrame:
        """Revenue share per product category."""
        sql = """
            SELECT
                dp.category,
                COUNT(fs.sale_id)           AS total_orders,
                SUM(fs.total_amount)        AS total_revenue,
                ROUND(
                    SUM(fs.total_amount) * 100.0
                    / SUM(SUM(fs.total_amount)) OVER (), 2
                )                           AS revenue_share_pct
            FROM fact_sales fs
            JOIN dim_products dp ON fs.product_id = dp.product_id
            WHERE fs.status = 'Completed'
            GROUP BY dp.category
            ORDER BY total_revenue DESC;
        """
        df = _to_df(self.db.execute_query(sql))
        df.to_csv(f"{OUTPUT_DIR}/category_breakdown.csv", index=False)
        logger.info("📊 Category breakdown saved.")
        return df

    # ── 7. Customer Repeat Purchase Analysis ─────────────────────
    def customer_analysis(self) -> pd.DataFrame:
        """Identifies high-value and repeat customers."""
        sql = """
            SELECT
                dc.customer_name,
                dc.customer_email,
                COUNT(fs.sale_id)           AS total_orders,
                SUM(fs.total_amount)        AS lifetime_value,
                AVG(fs.total_amount)        AS avg_order_value,
                MIN(fs.order_date)          AS first_order,
                MAX(fs.order_date)          AS last_order
            FROM fact_sales fs
            JOIN dim_customers dc ON fs.customer_id = dc.customer_id
            WHERE fs.status = 'Completed'
            GROUP BY dc.customer_name, dc.customer_email
            ORDER BY lifetime_value DESC;
        """
        df = _to_df(self.db.execute_query(sql))
        df.to_csv(f"{OUTPUT_DIR}/customer_analysis.csv", index=False)
        logger.info("📊 Customer analysis saved.")
        return df

    # ── 8. Run All Reports ────────────────────────────────────────
    def run_all(self):
        """Generates all reports and prints summaries to console."""
        print("\n" + "="*60)
        print("  📈 SALES ANALYTICS REPORT")
        print("="*60)

        print("\n📌 REVENUE SUMMARY")
        print(self.revenue_summary().to_string(index=False))

        print("\n📌 MONTHLY REVENUE TREND")
        print(self.monthly_revenue().to_string(index=False))

        print("\n📌 REVENUE BY REGION")
        print(self.revenue_by_region().to_string(index=False))

        print("\n📌 TOP PRODUCTS")
        print(self.top_products().to_string(index=False))

        print("\n📌 SALESPERSON LEADERBOARD")
        print(self.salesperson_leaderboard().to_string(index=False))

        print("\n📌 CATEGORY BREAKDOWN")
        print(self.category_breakdown().to_string(index=False))

        print("\n📌 CUSTOMER ANALYSIS (Top 10)")
        print(self.customer_analysis().head(10).to_string(index=False))

        print(f"\n✅ All reports saved to: {OUTPUT_DIR}/")
        print("="*60)


if __name__ == "__main__":
    analytics = SalesAnalytics()
    analytics.run_all()
