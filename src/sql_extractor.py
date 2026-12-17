"""Extract and join customer, product, and sales tables via SQL.

Supports executing the standard SQL queries against a live MySQL 8.0 server
or falling back deterministically to a local SQLite mirror populated from
data/raw/*.csv when MySQL is unavailable.
"""

from __future__ import annotations

import argparse
import os
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
INTERIM_DIR = PROJECT_ROOT / "data" / "interim"
DOCS_DIR = PROJECT_ROOT / "docs"
SQL_DIR = PROJECT_ROOT / "sql"

EXTRACT_SQL_PATH = SQL_DIR / "03_extract_joined_sales.sql"
CHECKS_SQL_PATH = SQL_DIR / "04_raw_kpi_checks.sql"
DEFAULT_OUTPUT_CSV = INTERIM_DIR / "joined_sales_raw.csv"
DEFAULT_AUDIT_MD = DOCS_DIR / "sql_extraction_audit.md"
SQLITE_DB_PATH = INTERIM_DIR / "sales_raw.db"

SQLITE_DDL = """
DROP TABLE IF EXISTS sales;
DROP TABLE IF EXISTS product;
DROP TABLE IF EXISTS customer;

CREATE TABLE customer (
    record_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id     TEXT NOT NULL,
    customer_name   TEXT,
    email           TEXT,
    segment         TEXT,
    region          TEXT,
    city            TEXT,
    state           TEXT,
    signup_date_raw TEXT
);

CREATE TABLE product (
    record_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    product_id     TEXT NOT NULL,
    product_name   TEXT,
    category       TEXT,
    sub_category   TEXT,
    unit_price_raw TEXT,
    unit_cost_raw  TEXT,
    supplier       TEXT
);

CREATE TABLE sales (
    record_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_id   TEXT NOT NULL,
    order_id         TEXT NOT NULL,
    order_date_raw   TEXT,
    ship_date_raw    TEXT,
    customer_id      TEXT,
    product_id       TEXT,
    quantity         REAL,
    unit_price_raw   TEXT,
    discount_raw     TEXT,
    sales_channel    TEXT,
    payment_method   TEXT,
    region_override  TEXT
);
"""


def _split_sql_statements(sql_text: str) -> list[str]:
    """Strip SQL line comments and split semicolon-terminated statements."""
    cleaned_lines = [
        line for line in sql_text.splitlines() if not line.lstrip().startswith("--")
    ]
    joined = "\n".join(cleaned_lines)
    return [stmt.strip() for stmt in joined.split(";") if stmt.strip()]


def _prepare_sqlite_connection(db_path: Path) -> sqlite3.Connection:
    """Create a fresh SQLite mirror loaded with raw CSV tables."""
    os.makedirs(db_path.parent, exist_ok=True)
    if db_path.exists():
        db_path.unlink()

    conn = sqlite3.connect(db_path)
    conn.executescript(SQLITE_DDL)

    table_files = {
        "customer": RAW_DIR / "raw_customers.csv",
        "product": RAW_DIR / "raw_products.csv",
        "sales": RAW_DIR / "raw_sales.csv",
    }
    for table_name, csv_path in table_files.items():
        df = pd.read_csv(csv_path)
        df.to_sql(table_name, conn, if_exists="append", index=False)

    conn.commit()
    return conn


def _try_mysql_connection() -> Any | None:
    """Return a MySQL connection if configured and reachable, else None."""
    try:
        import mysql.connector
    except ImportError:
        return None

    try:
        return mysql.connector.connect(
            host=os.getenv("MYSQL_HOST", "localhost"),
            port=int(os.getenv("MYSQL_PORT", "3306")),
            user=os.getenv("MYSQL_USER", "root"),
            password=os.getenv("MYSQL_PASSWORD", ""),
            database=os.getenv("MYSQL_DATABASE", "sales_analytics"),
            connection_timeout=3,
        )
    except Exception:
        return None


def _run_select(conn: Any, query: str) -> pd.DataFrame:
    """Execute a SQL SELECT statement and return a DataFrame."""
    cursor = conn.cursor()
    try:
        cursor.execute(query)
        rows = cursor.fetchall()
        columns = [desc[0] for desc in cursor.description]
    finally:
        cursor.close()
    return pd.DataFrame(rows, columns=columns)


def _format_markdown_table(df: pd.DataFrame) -> str:
    """Render a DataFrame as a GitHub-flavored Markdown table."""
    headers = " | ".join(str(col) for col in df.columns)
    separator = " | ".join("---" for _ in df.columns)
    lines = [f"| {headers} |", f"| {separator} |"]
    for _, row in df.iterrows():
        vals = " | ".join(str(v) for v in row.tolist())
        lines.append(f"| {vals} |")
    return "\n".join(lines)


def write_audit_report(
    audit_path: Path,
    engine_label: str,
    joined_df: pd.DataFrame,
    check_frames: list[pd.DataFrame],
) -> None:
    """Persist SQL join and raw quality audit metrics to Markdown."""
    os.makedirs(audit_path.parent, exist_ok=True)
    key_counts, orphan_checks, sales_anomalies = check_frames

    report = "\n".join(
        [
            "# SQL Extraction & Raw Data Audit",
            "",
            f"- **Execution Engine:** `{engine_label}`",
            f"- **Join Query:** `sql/03_extract_joined_sales.sql`",
            f"- **Audit Query:** `sql/04_raw_kpi_checks.sql`",
            f"- **Extracted Joined Rows:** `{len(joined_df):,}`",
            f"- **Extracted Columns:** `{len(joined_df.columns)}`",
            "",
            "## 1. Raw Table Row Counts & Duplicate Keys",
            "",
            _format_markdown_table(key_counts),
            "",
            "## 2. Foreign Key Join Completeness",
            "",
            _format_markdown_table(orphan_checks),
            "",
            "## 3. Raw Sales Anomalies Identified Prior to Cleaning",
            "",
            _format_markdown_table(sales_anomalies),
            "",
        ]
    )
    audit_path.write_text(report, encoding="utf-8")


def extract_joined_sales(
    source: str = "auto",
    output_csv: Path = DEFAULT_OUTPUT_CSV,
    audit_md: Path = DEFAULT_AUDIT_MD,
) -> tuple[pd.DataFrame, str]:
    """Run SQL extraction + audit checks and save joined_sales_raw.csv."""
    conn: Any = None
    engine_label = ""

    if source in ("auto", "mysql"):
        conn = _try_mysql_connection()
        if conn is not None:
            engine_label = "MySQL 8.0 (sales_analytics)"
        elif source == "mysql":
            raise RuntimeError(
                "MySQL source requested, but unable to connect to MySQL server."
            )

    if conn is None:
        conn = _prepare_sqlite_connection(SQLITE_DB_PATH)
        engine_label = "SQLite 3 mirror (from data/raw/*.csv)"

    try:
        extract_stmts = _split_sql_statements(EXTRACT_SQL_PATH.read_text(encoding="utf-8"))
        check_stmts = _split_sql_statements(CHECKS_SQL_PATH.read_text(encoding="utf-8"))

        joined_df = _run_select(conn, extract_stmts[0])
        check_frames = [_run_select(conn, stmt) for stmt in check_stmts]

        os.makedirs(output_csv.parent, exist_ok=True)
        joined_df.to_csv(output_csv, index=False)
        write_audit_report(audit_md, engine_label, joined_df, check_frames)
        return joined_df, engine_label
    finally:
        conn.close()


def parse_args() -> argparse.Namespace:
    """Parse CLI options for SQL extraction."""
    parser = argparse.ArgumentParser(
        description="Extract joined sales, product, and customer records using SQL."
    )
    parser.add_argument(
        "--source",
        choices=("auto", "mysql", "sqlite"),
        default="auto",
        help="Database source to query (default: auto).",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    joined_df, engine_label = extract_joined_sales(source=args.source)
    print(f"Extraction engine: {engine_label}")
    print(f"Extracted {len(joined_df):,} joined rows ({len(joined_df.columns)} columns) -> {DEFAULT_OUTPUT_CSV}")
    print(f"Saved SQL audit report -> {DEFAULT_AUDIT_MD}")


if __name__ == "__main__":
    main()
