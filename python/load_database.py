"""
load_database.py
=================
Builds database/ecommerce.db (SQLite) from schema.sql and the raw CSVs in
data/raw/. Re-run any time the CSVs are regenerated.

Run:
    python python/load_database.py
"""

import os
import sqlite3
import pandas as pd

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RAW_DIR = os.path.join(PROJECT_ROOT, "data", "raw")
DB_PATH = os.path.join(PROJECT_ROOT, "database", "ecommerce.db")
SCHEMA_PATH = os.path.join(PROJECT_ROOT, "database", "schema.sql")

TABLE_FILES = [
    ("customers", "customers.csv"),
    ("products", "products.csv"),
    ("orders", "orders.csv"),
    ("order_items", "order_items.csv"),
    ("returns", "returns.csv"),
]


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    with open(SCHEMA_PATH, "r") as f:
        schema_sql = f.read()
    cur.executescript(schema_sql)
    conn.commit()

    for table, filename in TABLE_FILES:
        path = os.path.join(RAW_DIR, filename)
        df = pd.read_csv(path)
        # NaN -> None so NULLs are stored correctly for optional date columns
        df = df.where(pd.notna(df), None)
        df.to_sql(table, conn, if_exists="append", index=False)
        print(f"Loaded {len(df):,} rows into '{table}'")

    # quick sanity check: foreign keys enabled and hold
    cur.execute("PRAGMA foreign_key_check;")
    violations = cur.fetchall()
    if violations:
        print(f"WARNING: {len(violations)} foreign key violations found!")
        print(violations[:10])
    else:
        print("Foreign key integrity check passed: 0 violations.")

    conn.commit()
    conn.close()
    print(f"\nDatabase written to: {DB_PATH}")


if __name__ == "__main__":
    main()
