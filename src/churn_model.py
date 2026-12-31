from pathlib import Path

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    roc_auc_score,
    average_precision_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
PROCESSED = ROOT / "data" / "processed"
OUT = ROOT / "data" / "exports"

CUTOFF = pd.Timestamp("2025-03-31")
LABEL_END = pd.Timestamp("2025-06-30")


def build_frame(txns, customers):
    hist = txns[txns["txn_ts"] <= CUTOFF].copy()
    future = txns[(txns["txn_ts"] > CUTOFF) & (txns["txn_ts"] <= LABEL_END)]

    # first success by 31 Jan 2025, so there is some history
    first_success = (
        hist.loc[hist["status"] == "success"]
        .groupby("customer_id")["txn_ts"]
        .min()
    )
    eligible = first_success[first_success <= pd.Timestamp("2025-01-31")].index

    h = hist[hist["customer_id"].isin(eligible)]
    success = h[h["status"] == "success"]

    feats = success.groupby("customer_id").agg(
        frequency=("txn_id", "count"),
        monetary=("amount_inr", "sum"),
        avg_ticket=("amount_inr", "mean"),
        last_success=("txn_ts", "max"),
        first_success=("txn_ts", "min"),
        weekend_share=("is_weekend", "mean"),
        upi_share=("payment_method", lambda s: (s == "UPI").mean()),
    )
    attempts = h.groupby("customer_id").agg(
        attempts=("txn_id", "count"),
        failed=("status", lambda s: (s == "failed").sum()),
    )
    feats = feats.join(attempts, how="left")
    feats["fail_rate"] = feats["failed"] / feats["attempts"]
    feats["recency_days"] = (CUTOFF - feats["last_success"]).dt.days
    feats["tenure_days"] = (CUTOFF - feats["first_success"]).dt.days

    active_later = set(future.loc[future["status"] == "success", "customer_id"])
    feats["churned"] = (~feats.index.isin(active_later)).astype(int)

    meta = customers.set_index("customer_id")[["city", "acquisition_channel", "age"]]
    feats = feats.join(meta, how="left")
    return feats.reset_index()


def main():
    txns = pd.read_csv(PROCESSED / "transactions.csv", parse_dates=["txn_ts"])
    customers = pd.read_csv(PROCESSED / "customers.csv")
    df = build_frame(txns, customers)

    feature_cols = [
        "recency_days",
        "frequency",
        "monetary",
        "avg_ticket",
        "fail_rate",
        "upi_share",
        "weekend_share",
        "tenure_days",
    ]
    X = df[feature_cols]
    y = df["churned"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.25, random_state=42, stratify=y
    )
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_test_s = scaler.transform(X_test)

    model = LogisticRegression(max_iter=500)
    model.fit(X_train_s, y_train)
    proba = model.predict_proba(X_test_s)[:, 1]
    pred = (proba >= 0.5).astype(int)

    auc = roc_auc_score(y_test, proba)
    ap = average_precision_score(y_test, proba)
    report = classification_report(y_test, pred, digits=3)

    coefs = pd.DataFrame(
        {"feature": feature_cols, "coef": model.coef_[0]}
    ).sort_values("coef", key=abs, ascending=False)

    # recency almost is the label, so also fit without it
    cols_nr = [c for c in feature_cols if c != "recency_days"]
    scaler_nr = StandardScaler()
    Xtr = scaler_nr.fit_transform(X_train[cols_nr])
    Xte = scaler_nr.transform(X_test[cols_nr])
    model_nr = LogisticRegression(max_iter=500)
    model_nr.fit(Xtr, y_train)
    proba_nr = model_nr.predict_proba(Xte)[:, 1]
    auc_nr = roc_auc_score(y_test, proba_nr)

    OUT.mkdir(parents=True, exist_ok=True)
    coefs.to_csv(OUT / "churn_model_coefs.csv", index=False)
    df.to_csv(OUT / "churn_model_features.csv", index=False)

    lines = [
        "Churn model notes",
        "Label: no successful payment between 2025-04-01 and 2025-06-30.",
        "Features use only transactions up to 2025-03-31.",
        f"Eligible customers: {len(df):,}",
        f"Churn rate in eligible set: {y.mean():.3f}",
        f"Holdout ROC-AUC: {auc:.3f}",
        f"Holdout average precision: {ap:.3f}",
        f"Holdout ROC-AUC without recency: {auc_nr:.3f}",
        "",
        report,
        "",
        "Coefficients (standardised):",
        coefs.to_string(index=False),
        "",
        "This is a simple baseline, not a production score. Recency does most of the work.",
    ]
    text = "\n".join(lines)
    (OUT / "churn_model_metrics.txt").write_text(text)
    print(text)


if __name__ == "__main__":
    main()
