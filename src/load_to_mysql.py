"""Load raw CSV datasets into MySQL 8.0 tables (customer, product, sales)."""

from __future__ import annotations

import os
from pathlib import Path

import mysql.connector
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
SCHEMA_SQL = PROJECT_ROOT / "sql" / "01_schema.sql"


def get_mysql_connection(database: str | None = None):
    """Connect to MySQL using environment variables with sensible local defaults."""
    kwargs = {
        "host": os.getenv("MYSQL_HOST", "localhost"),
        "port": int(os.getenv("MYSQL_PORT", "3306")),
        "user": os.getenv("MYSQL_USER", "root"),
        "password": os.getenv("MYSQL_PASSWORD", ""),
    }
    if database:
        kwargs["database"] = database
    return mysql.connector.connect(**kwargs)


def execute_schema(conn) -> None:
    """Execute DDL statements from sql/01_schema.sql."""
    sql_text = SCHEMA_SQL.read_text(encoding="utf-8")
    cursor = conn.cursor()
    for statement in [s.strip() for s in sql_text.split(";") if s.strip()]:
        cursor.execute(statement)
    conn.commit()
    cursor.close()


def _load_dataframe(conn, table_name: str, df: pd.DataFrame) -> int:
    """Bulk-insert a DataFrame into a MySQL table using parameterized batches."""
    cols = list(df.columns)
    placeholders = ", ".join(["%s"] * len(cols))
    col_list = ", ".join(cols)
    query = f"INSERT INTO {table_name} ({col_list}) VALUES ({placeholders})"

    # Replace NaN with None for SQL NULL binding
    records = [
        tuple(None if pd.isna(v) else v for v in row)
        for row in df.itertuples(index=False, name=None)
    ]

    cursor = conn.cursor()
    cursor.executemany(query, records)
    conn.commit()
    inserted = cursor.rowcount
    cursor.close()
    return inserted


def main() -> None:
    db_name = os.getenv("MYSQL_DATABASE", "sales_analytics")
    try:
        conn = get_mysql_connection()
    except mysql.connector.Error as exc:
        raise SystemExit(
            f"Unable to connect to MySQL ({exc}). "
            "Ensure MySQL Server is running and MYSQL_USER / MYSQL_PASSWORD env vars are set."
        ) from exc

    try:
        execute_schema(conn)
        conn.database = db_name

        customers = pd.read_csv(RAW_DIR / "raw_customers.csv")
        products = pd.read_csv(RAW_DIR / "raw_products.csv")
        sales = pd.read_csv(RAW_DIR / "raw_sales.csv")

        c_rows = _load_dataframe(conn, "customer", customers)
        p_rows = _load_dataframe(conn, "product", products)
        s_rows = _load_dataframe(conn, "sales", sales)

        print(f"Loaded into MySQL `{db_name}`: customer={c_rows}, product={p_rows}, sales={s_rows}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
