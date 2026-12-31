# Payments customer analytics

I built this while looking at analyst roles. A lot of the JDs wanted SQL, Python, and some RFM / retention / churn work, and I didn't want another sales dashboard.

The data is synthetic. I could not find a public customer-level Indian payments file with UPI, cards, wallet, merchant category and fail reasons that I was allowed to reuse, so `src/generate_data.py` makes a seeded dump. 7,200 customers, Jan 2024 to Jun 2025, amounts in INR. Please don't treat the numbers as market facts. They only reflect the generator.

## What's here

- `data/raw` messy extract
- `data/processed` cleaned tables
- `sql/` SQLite schema and 12 queries
- `notebooks/01_eda.ipynb` first look, already run
- `src/` cleaning, db load, charts, a small churn baseline
- `images/` charts
- `data/exports/powerbi` CSVs I would load into Power BI

## How to run

```
pip install -r requirements.txt
make all
```

That regenerates the dump, cleans it, builds `data/payments.db`, runs the SQL, writes charts, fits the churn model, exports the Power BI files, and re-runs the notebook.

## Cleaning notes

The raw file has the usual junk. `UPI` vs `upi`. `Bangalore` vs `Bengaluru`. Amounts written as `Rs 1,200`. Test transactions, duplicate txn ids, missing customer ids.

Dates were the annoying part. The dump mixes ISO timestamps with `DD/MM/YYYY`. I first used pandas `dayfirst=True` and it quietly flipped ISO dates like `2025-01-07` into July, so I parse by format instead.

Failed payments stay in the table because I need them for fail-rate cuts. RFM and retention only use successful payments. Refunds reverse the original amount.

Snapshot date for RFM and the 90-day churn flag is 1 Jul 2025.

Churn here means: at least one successful payment, first success at least 90 days before the snapshot, and no successful payment in the last 90 days.

## SQL

The queries cover monthly KPIs, payment method mix (with month-on-month share change), category GMV, fail rate by method, failure reasons, RFM scores and segments, revenue by segment, cohort retention, 90-day churn flags, running GMV, and new vs repeat GMV. Files are numbered in `sql/`.

## What I found

Successful GMV over the 18 months is about ₹25.1 crore. January 2024 is small because the book is still filling up, so I would not treat early-2024 growth as a product result. October 2024 GMV is 46% above September, which lines up with the festive bump in the generator.

UPI's share of successful payments moved from 60.6% in Jan 2024 to 70.9% in Jun 2025. UPI also fails less often: 7.0% of UPI attempts failed, against 15.9% for netbanking and about 12-13% for cards. Overall fail rate is 8.5%.

Five days sit well above the usual daily fail rate (around 23-29%): 31 Mar 2024, 15 Aug 2024, 1 Nov 2024, 26 Jan 2025 and 1 Apr 2025. On a real extract I would check those dates against gateway logs before calling them bank downtime.

Food delivery and grocery are 34% of successful transactions, but insurance and travel are 43% of GMV. Average insurance ticket is about ₹8,400. For an insurance marketplace that split matters. A frequency campaign and a high-ticket retention campaign are different jobs.

Champions are 14.7% of paying customers and 40.8% of revenue. Champions plus Loyal are 28.5% of customers and 70.6% of revenue. Hibernating is the other side of that: 28.0% of customers and 3.0% of revenue.

Month-1 retention averages 66.8%. By month 3 it is 55.4%, and by month 6 it is about 47.9%, then it mostly sits there. 90-day churn among eligible customers is 34.5% (2,268 of 6,567). By March 2025, repeat customers already account for 91.8% of that month's GMV.

Fail rate barely shows up in the churn model. Recency does most of the work (holdout ROC-AUC 0.94). Without recency the AUC is still 0.87, mostly from frequency and monetary. I would not put this model into production. It is a baseline, and the label is close to "hasn't paid recently", which recency already measures.

## Power BI

I did not build the dashboard in this repo. If I did, I would load the files in `data/exports/powerbi`.

Pages I would keep: overview (monthly GMV, fail rate, UPI share, paying customers), payments (method mix, fail rate, failure reasons, category GMV), customers (RFM table, revenue vs customer share, churn flag by city and channel), and retention (cohort heatmap, new vs repeat GMV).

Slicers for month, city, payment method and merchant category. Failed payments stay on the payments page and off the RFM page.

## Limitations / next

This is generated data. Cohort sizes in 2025 get smaller because fewer customers sign up late in the window. NTILE scores are relative, so the segment cuts will move if the customer mix changes. The churn model uses a random holdout, not a later time period, which is a bit generous.

If I come back to this I would build the Power BI file, and I would refit the churn model on a later holdout instead of a random split.
