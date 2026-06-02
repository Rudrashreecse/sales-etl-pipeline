"""
etl/load.py
Load stage: inserts clean data into MySQL dimension and fact tables.
Uses upsert logic to safely re-run without duplicates.
"""

import pandas as pd
import logging
from database.db_connection import DatabaseConnection

logger = logging.getLogger(__name__)


class Loader:
    def __init__(self):
        self.db = DatabaseConnection()

    # ─────────────────────────────────────────────────────────────
    # Private: get or insert dimension rows, return their IDs
    # ─────────────────────────────────────────────────────────────

    def _get_or_insert(self, table: str, column: str, value: str, id_col: str) -> int:
        """
        Looks up a value in a dimension table.
        Inserts it if it doesn't exist. Returns the primary key.
        """
        select_sql = f"SELECT {id_col} FROM {table} WHERE {column} = %s"
        rows = self.db.execute_query(select_sql, (value,))
        if rows:
            return rows[0][id_col]

        insert_sql = f"INSERT INTO {table} ({column}) VALUES (%s)"
        self.db.execute_write(insert_sql, (value,))
        rows = self.db.execute_query(select_sql, (value,))
        return rows[0][id_col]

    def _get_or_insert_customer(self, name: str, email: str) -> int:
        """Upsert customer by email (email is the unique key)."""
        select_sql = "SELECT customer_id FROM dim_customers WHERE customer_email = %s"
        rows = self.db.execute_query(select_sql, (email,))
        if rows:
            return rows[0]["customer_id"]
        insert_sql = "INSERT INTO dim_customers (customer_name, customer_email) VALUES (%s, %s)"
        self.db.execute_write(insert_sql, (name, email))
        rows = self.db.execute_query(select_sql, (email,))
        return rows[0]["customer_id"]

    def _get_or_insert_product(self, name: str, category: str) -> int:
        """Upsert product by name + category."""
        select_sql = "SELECT product_id FROM dim_products WHERE product_name = %s AND category = %s"
        rows = self.db.execute_query(select_sql, (name, category))
        if rows:
            return rows[0]["product_id"]
        insert_sql = "INSERT INTO dim_products (product_name, category) VALUES (%s, %s)"
        self.db.execute_write(insert_sql, (name, category))
        rows = self.db.execute_query(select_sql, (name, category))
        return rows[0]["product_id"]

    # ─────────────────────────────────────────────────────────────
    # Public: load dimensions
    # ─────────────────────────────────────────────────────────────

    def load_dimensions(self, df: pd.DataFrame) -> dict:
        """
        Populates all dimension tables from the clean DataFrame.
        Returns a mapping dict for use during fact table load.
        """
        logger.info("📤 Loading dimension tables...")

        customer_map    = {}
        product_map     = {}
        salesperson_map = {}
        region_map      = {}

        for _, row in df.iterrows():
            email = row["customer_email"]
            if email not in customer_map:
                customer_map[email] = self._get_or_insert_customer(
                    row["customer_name"], email
                )

            prod_key = (row["product"], row["category"])
            if prod_key not in product_map:
                product_map[prod_key] = self._get_or_insert_product(*prod_key)

            sp = row["salesperson"]
            if sp not in salesperson_map:
                salesperson_map[sp] = self._get_or_insert(
                    "dim_salespersons", "salesperson_name", sp, "salesperson_id"
                )

            region = row["region"]
            if region not in region_map:
                region_map[region] = self._get_or_insert(
                    "dim_regions", "region_name", region, "region_id"
                )

        logger.info("✅ Dimension tables loaded.")
        return {
            "customers":    customer_map,
            "products":     product_map,
            "salespersons": salesperson_map,
            "regions":      region_map,
        }

    # ─────────────────────────────────────────────────────────────
    # Public: load fact table
    # ─────────────────────────────────────────────────────────────

    def load_facts(self, df: pd.DataFrame, dimension_maps: dict) -> int:
        """
        Inserts rows into fact_sales.
        Skips rows with order_ids that already exist (idempotent).

        Returns:
            Number of rows inserted.
        """
        logger.info("📤 Loading fact_sales table...")

        existing_ids = {
            row["order_id"]
            for row in self.db.execute_query("SELECT order_id FROM fact_sales")
        }

        insert_sql = """
            INSERT INTO fact_sales
                (order_id, customer_id, product_id, salesperson_id,
                 region_id, quantity, unit_price, order_date, status)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """

        batch = []
        skipped = 0

        for _, row in df.iterrows():
            if row["order_id"] in existing_ids:
                skipped += 1
                continue

            customer_id    = dimension_maps["customers"][row["customer_email"]]
            product_id     = dimension_maps["products"][(row["product"], row["category"])]
            salesperson_id = dimension_maps["salespersons"][row["salesperson"]]
            region_id      = dimension_maps["regions"][row["region"]]

            batch.append((
                int(row["order_id"]),
                customer_id,
                product_id,
                salesperson_id,
                region_id,
                int(row["quantity"]),
                float(row["unit_price"]),
                row["order_date"].strftime("%Y-%m-%d"),
                row["status"],
            ))

        if batch:
            self.db.execute_write(insert_sql, many=True, data=batch)

        inserted = len(batch)
        logger.info(f"✅ Inserted {inserted} rows into fact_sales. Skipped {skipped} duplicates.")
        return inserted

    # ─────────────────────────────────────────────────────────────
    # Public: write ETL audit log
    # ─────────────────────────────────────────────────────────────

    def log_audit(self, pipeline_run: str, stage: str,
                  records_input: int, records_output: int,
                  records_skipped: int, status: str, message: str = ""):
        sql = """
            INSERT INTO etl_audit_log
                (pipeline_run, stage, records_input, records_output,
                 records_skipped, status, message)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
        """
        self.db.execute_write(sql, (
            pipeline_run, stage, records_input,
            records_output, records_skipped, status, message
        ))
        logger.info(f"📋 Audit log written: [{stage}] {status}")
