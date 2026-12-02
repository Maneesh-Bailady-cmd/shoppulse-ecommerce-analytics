"""
ShopPulse PostgreSQL Loader
---------------------------
Creates tables from sql/schema.sql and bulk-loads data/processed/*.csv into
a target PostgreSQL instance configured via SHOPPULSE_PG_URI.

Usage:
  set SHOPPULSE_PG_URI=postgresql://postgres:password@localhost:5432/shoppulse
  python src/load_postgres.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg2

BASE_DIR = Path(__file__).resolve().parent.parent
PROC_DIR = BASE_DIR / "data" / "processed"
SCHEMA_PATH = BASE_DIR / "sql" / "schema.sql"

TABLE_LOAD_ORDER = [
    "customers",
    "products",
    "orders",
    "order_items",
    "payments",
    "deliveries",
    "returns",
]


def main() -> None:
    pg_uri = os.getenv("SHOPPULSE_PG_URI")
    if not pg_uri:
        print(
            "SHOPPULSE_PG_URI environment variable is not set.\n"
            "Example: postgresql://postgres:password@localhost:5432/shoppulse\n"
            "For local SQL execution without a PostgreSQL server, run: python src/sql_runner.py"
        )
        sys.exit(1)

    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with psycopg2.connect(pg_uri) as conn:
        with conn.cursor() as cur:
            print("Executing sql/schema.sql...")
            cur.execute(schema_sql)
            for table in TABLE_LOAD_ORDER:
                csv_file = PROC_DIR / f"{table}.csv"
                print(f"Loading {csv_file.name} -> {table}...")
                with csv_file.open("r", encoding="utf-8") as f:
                    cur.copy_expert(f"COPY {table} FROM STDIN WITH CSV HEADER NULL ''", f)
        conn.commit()
    print("All 7 tables loaded into PostgreSQL successfully.")


if __name__ == "__main__":
    main()
