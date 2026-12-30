from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
SQL_OUT = ROOT / "data" / "exports" / "sql"
IMG = ROOT / "images"
PROCESSED = ROOT / "data" / "processed"

sns.set_theme(style="whitegrid", context="talk")
plt.rcParams["figure.dpi"] = 120
plt.rcParams["savefig.bbox"] = "tight"
plt.rcParams["axes.titlesize"] = 13
plt.rcParams["axes.labelsize"] = 11


def save(fig, name):
    IMG.mkdir(parents=True, exist_ok=True)
    fig.savefig(IMG / name)
    plt.close(fig)
    print("wrote", name)


def monthly_gmv():
    df = pd.read_csv(SQL_OUT / "01_monthly_kpis.csv")
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.plot(df["txn_month"], df["gmv_inr"] / 1e7, marker="o", color="#1f4e79")
    ax.set_title("Successful payment GMV by month")
    ax.set_ylabel("GMV (INR crore)")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=60)
    save(fig, "monthly_gmv.png")


def method_mix():
    df = pd.read_csv(SQL_OUT / "02_payment_method_trends.csv")
    pivot = df.pivot(index="txn_month", columns="payment_method", values="success_share_pct")
    fig, ax = plt.subplots(figsize=(10, 4.8))
    pivot.plot(ax=ax, marker="o")
    ax.set_title("Share of successful payments by method")
    ax.set_ylabel("Share (%)")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=60)
    ax.legend(title="", fontsize=9)
    save(fig, "payment_method_mix.png")


def fail_by_method():
    tx = pd.read_csv(PROCESSED / "transactions.csv")
    rates = (
        tx.groupby("payment_method")["status"]
        .apply(lambda s: (s == "failed").mean() * 100)
        .sort_values(ascending=False)
    )
    fig, ax = plt.subplots(figsize=(8, 4.5))
    rates.plot(kind="bar", ax=ax, color="#b85c38")
    ax.set_title("Failed payment rate by method")
    ax.set_ylabel("Fail rate (%)")
    ax.set_xlabel("")
    ax.tick_params(axis="x", rotation=20)
    save(fig, "fail_rate_by_method.png")


def category_gmv():
    df = pd.read_csv(SQL_OUT / "03_merchant_category.csv")
    fig, ax = plt.subplots(figsize=(9, 5))
    sns.barplot(data=df, y="merchant_category", x="gmv_inr", ax=ax, color="#2f6f4e")
    ax.set_title("Successful GMV by merchant category")
    ax.set_xlabel("GMV (INR)")
    ax.set_ylabel("")
    save(fig, "gmv_by_category.png")


def rfm_chart():
    df = pd.read_csv(SQL_OUT / "08_revenue_by_segment.csv")
    df = df.sort_values("revenue_share_pct", ascending=False)
    plot_df = df.melt(
        id_vars="segment",
        value_vars=["customer_share_pct", "revenue_share_pct"],
        var_name="metric",
        value_name="share_pct",
    )
    plot_df["metric"] = plot_df["metric"].map(
        {
            "customer_share_pct": "Customer share",
            "revenue_share_pct": "Revenue share",
        }
    )
    fig, ax = plt.subplots(figsize=(10, 5.4))
    sns.barplot(
        data=plot_df,
        y="segment",
        x="share_pct",
        hue="metric",
        ax=ax,
        palette=["#9bb7d4", "#1f4e79"],
    )
    ax.set_title("RFM segments: customer share vs revenue share")
    ax.set_xlabel("Share (%)")
    ax.set_ylabel("")
    ax.legend(title="", fontsize=9)
    save(fig, "rfm_segments.png")


def cohort_heatmap():
    df = pd.read_csv(SQL_OUT / "09_cohort_retention.csv")
    mat = df.pivot(index="cohort_month", columns="month_index", values="retention_pct")
    fig, ax = plt.subplots(figsize=(12, 7))
    sns.heatmap(
        mat,
        annot=True,
        fmt=".0f",
        cmap="YlGnBu",
        vmin=0,
        vmax=100,
        ax=ax,
        annot_kws={"size": 7},
        cbar_kws={"label": "Retention %"},
    )
    ax.set_title("Monthly cohort retention after first successful payment")
    ax.set_xlabel("Months since first payment")
    ax.set_ylabel("Cohort month")
    save(fig, "cohort_retention_heatmap.png")


def daily_fail_spikes():
    tx = pd.read_csv(PROCESSED / "transactions.csv", parse_dates=["txn_date"])
    daily = tx.groupby("txn_date").apply(
        lambda g: pd.Series(
            {
                "attempts": len(g),
                "fail_rate_pct": (g["status"] == "failed").mean() * 100,
            }
        ),
        include_groups=False,
    )
    plot_daily = daily[daily["attempts"] >= 30]
    fig, ax = plt.subplots(figsize=(10, 4.2))
    ax.plot(plot_daily.index, plot_daily["fail_rate_pct"], color="#6b4c7a", linewidth=1)
    ax.axhline(
        plot_daily["fail_rate_pct"].median(), color="grey", linestyle="--", linewidth=1
    )
    ax.set_title("Daily fail rate (days with at least 30 attempts)")
    ax.set_ylabel("Fail rate (%)")
    save(fig, "daily_fail_rate.png")
    # ignore tiny days; 4 txns can print a 50% fail rate
    spikes = daily[
        (daily["attempts"] >= 50)
        & (daily["fail_rate_pct"] > daily["fail_rate_pct"].median() + 8)
    ]
    spikes.to_csv(ROOT / "data" / "exports" / "fail_rate_spike_days.csv")
    print("spike days:", len(spikes))


def main():
    monthly_gmv()
    method_mix()
    fail_by_method()
    category_gmv()
    rfm_chart()
    cohort_heatmap()
    daily_fail_spikes()


if __name__ == "__main__":
    main()
