from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "processed"

CITY_MAP = {
    "new delhi": "New Delhi",
    "delhi": "New Delhi",
    "delhi ncr": "New Delhi",
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "hyderabad": "Hyderabad",
    "pune": "Pune",
    "chennai": "Chennai",
    "kolkata": "Kolkata",
    "ahmedabad": "Ahmedabad",
    "jaipur": "Jaipur",
    "lucknow": "Lucknow",
    "kochi": "Kochi",
    "chandigarh": "Chandigarh",
}

METHOD_MAP = {
    "upi": "UPI",
    "upi_qr": "UPI",
    "debit_card": "debit_card",
    "debit card": "debit_card",
    "debit": "debit_card",
    "credit_card": "credit_card",
    "credit card": "credit_card",
    "cc": "credit_card",
    "credit": "credit_card",
    "wallet": "wallet",
    "paytm_wallet": "wallet",
    "netbanking": "netbanking",
    "net banking": "netbanking",
    "nb": "netbanking",
    "net_banking": "netbanking",
}

STATUS_MAP = {
    "success": "success",
    "captured": "success",
    "failed": "failed",
    "declined": "failed",
    "refunded": "refunded",
    "refund": "refunded",
}


def parse_amount(series):
    cleaned = (
        series.astype(str)
        .str.replace("Rs", "", regex=False)
        .str.replace("INR", "", regex=False)
        .str.replace(",", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce")


def parse_ts(series):
    # dump mixes ISO, DD/MM/YYYY and 01-Jan-2024. dayfirst=True quietly
    # flipped ISO dates like 2025-01-07 into July, so parse by shape.
    s = series.astype(str).str.strip()
    out = pd.Series(pd.NaT, index=s.index, dtype="datetime64[ns]")

    iso = s.str.match(r"^\d{4}-\d{2}-\d{2}")
    ymd_slash = s.str.match(r"^\d{4}/\d{2}/\d{2}")
    dmy_slash = s.str.match(r"^\d{2}/\d{2}/\d{4}")
    dmon = s.str.match(r"^\d{2}-[A-Za-z]{3}-\d{4}")

    out.loc[iso] = pd.to_datetime(s.loc[iso], errors="coerce")
    out.loc[ymd_slash] = pd.to_datetime(
        s.loc[ymd_slash], format="%Y/%m/%d %H:%M", errors="coerce"
    )
    # signup dates sometimes land as DD/MM/YYYY with no time
    dmy_date_only = dmy_slash & ~s.str.contains(" ")
    dmy_with_time = dmy_slash & s.str.contains(" ")
    out.loc[dmy_date_only] = pd.to_datetime(
        s.loc[dmy_date_only], format="%d/%m/%Y", errors="coerce"
    )
    out.loc[dmy_with_time] = pd.to_datetime(
        s.loc[dmy_with_time], format="%d/%m/%Y %H:%M", errors="coerce"
    )
    out.loc[dmon] = pd.to_datetime(
        s.loc[dmon], format="%d-%b-%Y %H:%M:%S", errors="coerce"
    )

    leftover = out.isna()
    if leftover.any():
        out.loc[leftover] = pd.to_datetime(s.loc[leftover], errors="coerce")
    return out


def norm_city(series):
    key = series.astype(str).str.strip().str.lower()
    mapped = key.map(CITY_MAP)
    # leftover title-case if we already had a clean name
    fallback = series.astype(str).str.strip().str.title()
    return mapped.fillna(fallback)


def norm_category(series):
    return (
        series.astype(str)
        .str.strip()
        .str.lower()
        .str.replace(" ", "_", regex=False)
        .str.replace("-", "_", regex=False)
    )


def clean_customers(df):
    out = df.copy()
    out["customer_id"] = out["customer_id"].astype(str).str.strip()
    out = out[out["customer_id"].ne("") & out["customer_id"].ne("C000TEST")]
    out["signup_date"] = parse_ts(out["signup_date"]).dt.normalize()
    out["city"] = norm_city(out["city"])
    out["age"] = pd.to_numeric(out["age"], errors="coerce")
    missing_age = out["age"].isna().sum()
    out["age"] = out["age"].fillna(out["age"].median()).astype(int)
    out["acquisition_channel"] = out["acquisition_channel"].str.strip().str.lower()
    out["kyc_status"] = out["kyc_status"].str.strip().str.lower()
    out = out.drop_duplicates("customer_id")
    return out, missing_age


def clean_transactions(df, valid_customers):
    n0 = len(df)
    out = df.copy()
    notes = []

    out["txn_id"] = out["txn_id"].astype(str).str.strip()
    out["customer_id"] = out["customer_id"].fillna("").astype(str).str.strip()

    test_mask = out["txn_id"].str.startswith("TEST") | out["customer_id"].eq("C000TEST")
    notes.append(("test txns", int(test_mask.sum())))
    out = out.loc[~test_mask]

    missing_cust = out["customer_id"].eq("")
    notes.append(("missing customer_id", int(missing_cust.sum())))
    out = out.loc[~missing_cust]

    unknown = ~out["customer_id"].isin(valid_customers)
    notes.append(("customer_id not in master", int(unknown.sum())))
    out = out.loc[~unknown]

    before = len(out)
    out = out.drop_duplicates("txn_id", keep="first")
    notes.append(("duplicate txn_id", before - len(out)))

    out["txn_ts"] = parse_ts(out["txn_ts"])
    bad_ts = out["txn_ts"].isna()
    notes.append(("unparsed timestamps", int(bad_ts.sum())))
    out = out.loc[~bad_ts]

    out["amount_inr"] = parse_amount(out["amount"])
    bad_amt = out["amount_inr"].isna() | (out["amount_inr"] <= 0)
    notes.append(("bad amounts", int(bad_amt.sum())))
    out = out.loc[~bad_amt]

    method_key = out["payment_method"].astype(str).str.strip().str.lower()
    out["payment_method"] = method_key.map(METHOD_MAP)
    bad_method = out["payment_method"].isna()
    notes.append(("unknown payment method", int(bad_method.sum())))
    out = out.loc[~bad_method]

    status_key = out["status"].astype(str).str.strip().str.lower()
    out["status"] = status_key.map(STATUS_MAP)
    bad_status = out["status"].isna()
    notes.append(("unknown status", int(bad_status.sum())))
    out = out.loc[~bad_status]

    out["merchant_category"] = norm_category(out["merchant_category"])
    out["merchant_city"] = norm_city(out["merchant_city"])
    out["failure_reason"] = out["failure_reason"].fillna("").astype(str).str.strip()
    # refunds sometimes still carry a blank reason; that's fine
    out.loc[out["status"] != "failed", "failure_reason"] = ""

    out["txn_date"] = out["txn_ts"].dt.normalize()
    out["txn_month"] = out["txn_ts"].dt.to_period("M").astype(str)
    out["hour"] = out["txn_ts"].dt.hour
    out["weekday"] = out["txn_ts"].dt.day_name()
    out["is_weekend"] = out["txn_ts"].dt.day_of_week >= 5

    # signed amount: refunds reverse the original capture
    out["net_amount_inr"] = np.where(
        out["status"].eq("refunded"), -out["amount_inr"], out["amount_inr"]
    )
    out.loc[out["status"].eq("failed"), "net_amount_inr"] = 0.0

    cols = [
        "txn_id",
        "customer_id",
        "txn_ts",
        "txn_date",
        "txn_month",
        "hour",
        "weekday",
        "is_weekend",
        "amount_inr",
        "net_amount_inr",
        "payment_method",
        "merchant_category",
        "merchant_city",
        "status",
        "failure_reason",
    ]
    out = out[cols].sort_values(["txn_ts", "txn_id"]).reset_index(drop=True)
    notes.append(("rows in", n0))
    notes.append(("rows out", len(out)))
    return out, notes


def validate(customers, txns):
    problems = []
    if customers["customer_id"].duplicated().any():
        problems.append("duplicate customers")
    if txns["txn_id"].duplicated().any():
        problems.append("duplicate txn_id after clean")
    if txns["customer_id"].isna().any():
        problems.append("null customer_id")
    if not txns["customer_id"].isin(customers["customer_id"]).all():
        problems.append("txn customer missing from master")
    if (txns["amount_inr"] <= 0).any():
        problems.append("non-positive amount")
    if txns["txn_ts"].min() < pd.Timestamp("2024-01-01"):
        problems.append("txn before window")
    if txns["txn_ts"].max() > pd.Timestamp("2025-06-30 23:59:59"):
        problems.append("txn after window")
    allowed_status = {"success", "failed", "refunded"}
    if set(txns["status"].unique()) - allowed_status:
        problems.append("unexpected status")
    if problems:
        raise SystemExit("validation failed: " + "; ".join(problems))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    customers_raw = pd.read_csv(RAW / "customers.csv")
    txns_raw = pd.read_csv(RAW / "transactions.csv")

    customers, missing_age = clean_customers(customers_raw)
    txns, notes = clean_transactions(txns_raw, set(customers["customer_id"]))
    validate(customers, txns)

    customers.to_csv(OUT / "customers.csv", index=False)
    txns.to_csv(OUT / "transactions.csv", index=False)

    print(f"customers: {len(customers):,}  (filled {missing_age} missing ages with median)")
    for label, n in notes:
        print(f"  {label}: {n:,}")
    print("status mix:")
    print(txns["status"].value_counts().to_string())
    print("wrote", OUT)


if __name__ == "__main__":
    main()
