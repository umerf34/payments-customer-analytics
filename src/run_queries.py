import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB_PATH = ROOT / "data" / "payments.db"
SQL_DIR = ROOT / "sql"
OUT_DIR = ROOT / "data" / "exports" / "sql"


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    query_files = sorted(p for p in SQL_DIR.glob("*.sql") if p.name != "schema.sql")
    if not query_files:
        raise SystemExit("no query files found")

    for path in query_files:
        df = pd.read_sql_query(path.read_text(), conn)
        out = OUT_DIR / (path.stem + ".csv")
        df.to_csv(out, index=False)
        print(f"{path.name}: {len(df):,} rows -> {out.name}")

    conn.close()


if __name__ == "__main__":
    main()
