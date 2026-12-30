import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "payments.db"
PROCESSED = ROOT / "data" / "processed"
SCHEMA = ROOT / "sql" / "schema.sql"


def main():
    customers = pd.read_csv(PROCESSED / "customers.csv")
    txns = pd.read_csv(PROCESSED / "transactions.csv")
    txns["is_weekend"] = txns["is_weekend"].astype(int)

    if DB_PATH.exists():
        DB_PATH.unlink()

    conn = sqlite3.connect(DB_PATH)
    conn.executescript(SCHEMA.read_text())
    customers.to_sql("customers", conn, if_exists="append", index=False)
    txns.to_sql("transactions", conn, if_exists="append", index=False)

    n_c = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    n_t = conn.execute("SELECT COUNT(*) FROM transactions").fetchone()[0]
    conn.close()
    print(f"loaded {n_c:,} customers, {n_t:,} txns into {DB_PATH}")


if __name__ == "__main__":
    main()
