"""
database/db_connection.py
Handles MySQL database connection using a connection pool.
"""

import mysql.connector
from mysql.connector import pooling
import logging
import os

logger = logging.getLogger(__name__)


DB_CONFIG = {
    "host":     os.getenv("DB_HOST",     "localhost"),
    "port":     int(os.getenv("DB_PORT", "3306")),
    "user":     os.getenv("DB_USER",     "root"),
    "password": os.getenv("DB_PASSWORD", "your_password"),
    "database": os.getenv("DB_NAME",     "sales_analytics"),
}


class DatabaseConnection:
    """
    Manages a MySQL connection pool.
    Usage:
        db = DatabaseConnection()
        conn = db.get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT ...")
        conn.close()
    """

    _pool = None

    def __init__(self, pool_size: int = 5):
        if DatabaseConnection._pool is None:
            try:
                DatabaseConnection._pool = pooling.MySQLConnectionPool(
                    pool_name="sales_pool",
                    pool_size=pool_size,
                    **DB_CONFIG,
                )
                logger.info("✅ Database connection pool created successfully.")
            except mysql.connector.Error as e:
                logger.error(f"❌ Failed to create connection pool: {e}")
                raise

    def get_connection(self):
        """Returns a connection from the pool."""
        return DatabaseConnection._pool.get_connection()

    def execute_query(self, query: str, params: tuple = None):
        """Execute a SELECT query and return results as list of dicts."""
        conn = self.get_connection()
        try:
            cursor = conn.cursor(dictionary=True)
            cursor.execute(query, params or ())
            results = cursor.fetchall()
            return results
        except mysql.connector.Error as e:
            logger.error(f"Query execution failed: {e}")
            raise
        finally:
            cursor.close()
            conn.close()

    def execute_write(self, query: str, params: tuple = None, many: bool = False, data: list = None):
        """Execute INSERT / UPDATE / DELETE queries."""
        conn = self.get_connection()
        try:
            cursor = conn.cursor()
            if many and data:
                cursor.executemany(query, data)
            else:
                cursor.execute(query, params or ())
            conn.commit()
            return cursor.rowcount
        except mysql.connector.Error as e:
            conn.rollback()
            logger.error(f"Write operation failed: {e}")
            raise
        finally:
            cursor.close()
            conn.close()
