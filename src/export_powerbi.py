from pathlib import Path
import shutil

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
SQL_OUT = ROOT / "data" / "exports" / "sql"
OUT = ROOT / "data" / "exports" / "powerbi"


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    tx = pd.read_csv(PROCESSED / "transactions.csv")
    cu = pd.read_csv(PROCESSED / "customers.csv")
    rfm = pd.read_csv(SQL_OUT / "07_rfm_segments.csv")
    churn = pd.read_csv(SQL_OUT / "10_churn_flags.csv")

    tx.to_csv(OUT / "fact_transactions.csv", index=False)
    cu.to_csv(OUT / "dim_customers.csv", index=False)
    rfm.to_csv(OUT / "rfm_segments.csv", index=False)
    churn.to_csv(OUT / "churn_flags.csv", index=False)

    for name in [
        "01_monthly_kpis.csv",
        "02_payment_method_trends.csv",
        "03_merchant_category.csv",
        "08_revenue_by_segment.csv",
        "09_cohort_retention.csv",
        "12_new_vs_repeat.csv",
    ]:
        shutil.copy(SQL_OUT / name, OUT / name)

    print("power bi files in", OUT)


if __name__ == "__main__":
    main()
