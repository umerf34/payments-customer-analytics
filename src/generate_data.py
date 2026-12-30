"""
Synthetic Indian payments dump for this project.

I couldn't find a public customer-level file with UPI/card/wallet, merchant
category and fail reasons that I was allowed to reuse, so this script builds
one. Seed is fixed. Don't treat the numbers as market facts.
"""

from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_CUSTOMERS = 7200
START = pd.Timestamp("2024-01-01")
END = pd.Timestamp("2025-06-30 23:59:59")

CITIES = [
    ("New Delhi", 0.16),
    ("Mumbai", 0.15),
    ("Bengaluru", 0.13),
    ("Hyderabad", 0.09),
    ("Pune", 0.08),
    ("Chennai", 0.08),
    ("Kolkata", 0.07),
    ("Ahmedabad", 0.06),
    ("Jaipur", 0.05),
    ("Lucknow", 0.05),
    ("Kochi", 0.04),
    ("Chandigarh", 0.04),
]

# messy city spellings that show up in the raw dump
CITY_ALIASES = {
    "New Delhi": ["New Delhi", "Delhi", "NEW DELHI", "delhi ncr", "New delhi"],
    "Bengaluru": ["Bengaluru", "Bangalore", "bengaluru", "BLR"],
    "Mumbai": ["Mumbai", "mumbai", "Bombay"],
}

CHANNELS = ["organic", "referral", "paid_ads", "partner_app", "offline_qr"]
CHANNEL_P = [0.34, 0.18, 0.27, 0.13, 0.08]

CATEGORIES = {
    "grocery": (180, 0.55),
    "food_delivery": (320, 0.50),
    "ecommerce": (1450, 0.70),
    "travel": (4200, 0.65),
    "fuel": (900, 0.35),
    "utilities": (1100, 0.40),
    "insurance": (6800, 0.45),
    "entertainment": (450, 0.55),
    "healthcare": (1600, 0.60),
    "recharge": (249, 0.30),
}

# rough share of successful spend attempts
CAT_P = [0.16, 0.18, 0.14, 0.05, 0.08, 0.09, 0.04, 0.08, 0.07, 0.11]

METHODS = ["UPI", "debit_card", "credit_card", "wallet", "netbanking"]

FAIL_REASONS = {
    "UPI": (
        ["insufficient_funds", "upi_timeout", "bank_unavailable", "invalid_upi_pin", "daily_limit_exceeded"],
        [0.34, 0.24, 0.18, 0.14, 0.10],
    ),
    "debit_card": (
        ["insufficient_funds", "card_declined", "bank_unavailable", "3ds_failed", "expired_card"],
        [0.31, 0.27, 0.18, 0.16, 0.08],
    ),
    "credit_card": (
        ["insufficient_limit", "card_declined", "3ds_failed", "bank_unavailable", "expired_card"],
        [0.29, 0.26, 0.22, 0.15, 0.08],
    ),
    "wallet": (
        ["insufficient_wallet_balance", "wallet_timeout", "kyc_limit", "bank_unavailable"],
        [0.41, 0.27, 0.18, 0.14],
    ),
    "netbanking": (
        ["bank_unavailable", "otp_failed", "session_timeout", "insufficient_funds"],
        [0.33, 0.28, 0.22, 0.17],
    ),
}

# a couple of messy method labels in the raw file
METHOD_ALIASES = {
    "UPI": ["UPI", "upi", "Upi", "UPI_QR"],
    "debit_card": ["debit_card", "Debit Card", "DEBIT", "debit"],
    "credit_card": ["credit_card", "Credit Card", "CC", "credit"],
    "wallet": ["wallet", "Wallet", "WALLET", "paytm_wallet"],
    "netbanking": ["netbanking", "Net Banking", "NB", "net_banking"],
}

STATUS_ALIASES = {
    "success": ["success", "SUCCESS", "Success", "captured"],
    "failed": ["failed", "FAILED", "Failed", "declined"],
    "refunded": ["refunded", "REFUND", "Refunded"],
}

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"


def _choice(rng, items, p=None):
    return items[rng.choice(len(items), p=p)]


def _method_probs(month_idx, cust_type, rng):
    # UPI share drifts up over the 18 months
    upi = 0.58 + 0.012 * month_idx
    wallet = 0.14 - 0.003 * month_idx
    debit = 0.12
    credit = 0.10
    nb = 1.0 - (upi + wallet + debit + credit)
    p = np.array([upi, debit, credit, wallet, max(nb, 0.03)])
    if cust_type == "power":
        p = p * np.array([1.05, 0.9, 1.15, 0.95, 0.8])
    elif cust_type == "occasional":
        p = p * np.array([1.1, 1.0, 0.7, 1.15, 0.9])
    p = p / p.sum()
    # tiny jitter so it isn't identical every month
    p = p + rng.normal(0, 0.008, size=5)
    p = np.clip(p, 0.02, None)
    return p / p.sum()


def _fail_prob(method, hour, amount, bank_outage, cust_fail_mult):
    base = {
        "UPI": 0.065,
        "debit_card": 0.125,
        "credit_card": 0.118,
        "wallet": 0.082,
        "netbanking": 0.145,
    }[method]
    if hour >= 21 or hour <= 6:
        base += 0.025
    if amount > 15000:
        base += 0.03
    if bank_outage:
        base += 0.18
    return min(base * cust_fail_mult, 0.55)


def _amount(rng, category, ticket_mult):
    median, sigma = CATEGORIES[category]
    val = rng.lognormal(mean=np.log(median), sigma=sigma) * ticket_mult
    # keep most tickets in a believable band
    val = float(np.clip(val, 19, 85000))
    if category == "recharge":
        val = float(rng.choice([19, 49, 99, 199, 249, 299, 399, 599, 719]))
    return round(val, 2)


def _messy_city(rng, city):
    aliases = CITY_ALIASES.get(city)
    if aliases and rng.random() < 0.22:
        return _choice(rng, aliases)
    if rng.random() < 0.04:
        return city.upper()
    return city


def _messy_ts(rng, ts):
    r = rng.random()
    if r < 0.72:
        return ts.strftime("%Y-%m-%d %H:%M:%S")
    if r < 0.86:
        return ts.strftime("%d/%m/%Y %H:%M")
    if r < 0.95:
        return ts.strftime("%d-%b-%Y %H:%M:%S")
    return ts.strftime("%Y/%m/%d %H:%M")


def _messy_amount(rng, amount):
    r = rng.random()
    if r < 0.08:
        return f"{amount:,.2f}"
    if r < 0.11:
        return f"Rs {amount:.2f}"
    if r < 0.13:
        return f"INR {amount:,.0f}"
    return f"{amount:.2f}"


def build_customers(rng):
    city_names = [c[0] for c in CITIES]
    city_p = np.array([c[1] for c in CITIES])
    city_p = city_p / city_p.sum()

    rows = []
    for i in range(N_CUSTOMERS):
        cid = f"C{100000 + i}"
        # signups spread across the window, heavier in the first year
        # keep signups inside the window, with a bit more volume in 2024
        day_offset = int(rng.beta(1.15, 1.25) * 500)
        signup = START + pd.Timedelta(days=day_offset)
        if signup > pd.Timestamp("2025-05-20"):
            signup = pd.Timestamp("2025-05-20")
        city = _choice(rng, city_names, city_p)
        age = int(np.clip(rng.normal(32, 9), 18, 68))
        channel = _choice(rng, CHANNELS, CHANNEL_P)
        kyc = _choice(rng, ["verified", "pending", "verified", "verified"])
        rows.append(
            {
                "customer_id": cid,
                "signup_date": signup.strftime("%Y-%m-%d")
                if rng.random() > 0.06
                else signup.strftime("%d/%m/%Y"),
                "city": _messy_city(rng, city),
                "age": age if rng.random() > 0.015 else "",
                "acquisition_channel": channel,
                "kyc_status": kyc,
            }
        )
    return pd.DataFrame(rows), city_names


def _cust_profile(rng):
    r = rng.random()
    # type, monthly rate, ticket mult, fail mult, skip-month chance
    if r < 0.10:
        return "power", 9.0, 1.35, 0.75, 0.04
    if r < 0.38:
        return "regular", 4.2, 1.0, 1.0, 0.16
    if r < 0.68:
        return "occasional", 1.8, 0.85, 1.12, 0.42
    if r < 0.86:
        return "one_shot", 1.2, 0.9, 1.25, 0.0
    return "churner", 3.6, 1.05, 1.40, 0.12


def build_transactions(rng, customers):
    cat_names = list(CATEGORIES.keys())
    # bank timeout days - a few ugly spikes
    outage_days = set(
        pd.to_datetime(
            ["2024-03-31", "2024-08-15", "2024-11-01", "2025-01-26", "2025-04-01"]
        ).date
    )

    txns = []
    txn_n = 1

    for rec in customers.itertuples(index=False):
        signup = pd.to_datetime(rec.signup_date, dayfirst=("/" in str(rec.signup_date)))
        if pd.isna(signup):
            signup = START
        ctype, monthly_rate, ticket_mult, fail_mult, skip_p = _cust_profile(rng)

        # churners go quiet after a few months
        active_until = END
        if ctype == "churner":
            active_until = min(
                END, signup + pd.Timedelta(days=int(rng.integers(35, 140)))
            )
        elif ctype == "one_shot":
            active_until = min(
                END, signup + pd.Timedelta(days=int(rng.integers(4, 35)))
            )

        month_starts = pd.date_range(signup.normalize().replace(day=1), END, freq="MS")
        for ms in month_starts:
            month_end = min(END, ms + pd.offsets.MonthEnd(0) + pd.Timedelta(hours=23))
            window_start = max(signup, ms)
            window_end = min(active_until, month_end)
            if window_start > window_end:
                continue

            month_idx = (ms.year - 2024) * 12 + (ms.month - 1)
            # Diwali 2024 was early November; festive bump Oct-Nov
            season = 1.0
            if ms.month in (10, 11):
                season = 1.28
            if ms.month == 1:
                season = 0.92
            if ms.month == 3:
                season = 1.08  # year-end insurance / travel-ish

            lam = monthly_rate * season
            if rng.random() < skip_p:
                continue
            n = rng.poisson(lam)
            if ctype == "one_shot":
                n = 1 if rng.random() < 0.85 else int(rng.integers(0, 3))
            if n <= 0:
                continue

            span_days = max((window_end - window_start).days, 0)
            for _ in range(int(n)):
                day = window_start + pd.Timedelta(days=int(rng.integers(0, span_days + 1)))
                # pull some volume toward 1st-5th
                if rng.random() < 0.18:
                    day = day.replace(day=min(int(rng.integers(1, 6)), 28))
                    if day < window_start or day > window_end:
                        day = window_start

                hour = int(rng.choice(24, p=_hour_probs()))
                minute = int(rng.integers(0, 60))
                ts = pd.Timestamp(day.date()) + pd.Timedelta(hours=hour, minutes=minute)
                if ts < signup or ts > END:
                    continue

                category = _choice(rng, cat_names, CAT_P)
                method = _choice(rng, METHODS, _method_probs(month_idx, ctype, rng))
                amount = _amount(rng, category, ticket_mult)
                outage = ts.date() in outage_days
                failed = rng.random() < _fail_prob(
                    method, hour, amount, outage, fail_mult
                )

                status = "failed" if failed else "success"
                reason = ""
                if failed:
                    reasons, reason_p = FAIL_REASONS[method]
                    reason = _choice(rng, reasons, reason_p)
                elif rng.random() < 0.028 and category in (
                    "ecommerce",
                    "travel",
                    "entertainment",
                    "insurance",
                ):
                    status = "refunded"

                city = rec.city
                # a few txns happen while travelling
                if rng.random() < 0.06:
                    city = _choice(rng, [c[0] for c in CITIES])

                txns.append(
                    {
                        "txn_id": f"TXN{txn_n:08d}",
                        "customer_id": rec.customer_id,
                        "txn_ts": _messy_ts(rng, ts),
                        "amount": _messy_amount(rng, amount),
                        "payment_method": _choice(rng, METHOD_ALIASES[method])
                        if rng.random() < 0.18
                        else method,
                        "merchant_category": category
                        if rng.random() > 0.05
                        else category.replace("_", " ").title(),
                        "merchant_city": _messy_city(rng, city)
                        if city in CITY_ALIASES or rng.random() < 0.1
                        else city,
                        "status": _choice(rng, STATUS_ALIASES[status])
                        if rng.random() < 0.2
                        else status,
                        "failure_reason": reason,
                    }
                )
                txn_n += 1

    df = pd.DataFrame(txns)

    # drop test txns later; plant them here so cleaning has something to do
    n_test = 180
    test_rows = []
    for i in range(n_test):
        ts = START + pd.Timedelta(days=int(rng.integers(0, 540)), hours=int(rng.integers(0, 24)))
        test_rows.append(
            {
                "txn_id": f"TEST{i:05d}",
                "customer_id": "C000TEST",
                "txn_ts": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "amount": "1.00",
                "payment_method": "UPI",
                "merchant_category": "grocery",
                "merchant_city": "New Delhi",
                "status": "success",
                "failure_reason": "",
            }
        )
    df = pd.concat([df, pd.DataFrame(test_rows)], ignore_index=True)

    # duplicate a handful of rows
    dups = df.sample(n=90, random_state=SEED)
    df = pd.concat([df, dups], ignore_index=True)

    # some missing customer ids
    miss_idx = df.sample(n=70, random_state=7).index
    df.loc[miss_idx, "customer_id"] = ""

    # shuffle so it doesn't look sorted by customer
    df = df.sample(frac=1.0, random_state=SEED).reset_index(drop=True)
    return df


def _hour_probs():
    # evening peak, quiet overnight
    w = np.array(
        [
            0.6,
            0.4,
            0.3,
            0.25,
            0.3,
            0.5,
            1.0,
            1.6,
            2.2,
            2.6,
            2.8,
            3.0,
            3.1,
            2.9,
            2.7,
            2.8,
            3.0,
            3.4,
            4.0,
            4.6,
            4.8,
            4.2,
            2.8,
            1.4,
        ]
    )
    return w / w.sum()


def main():
    rng = np.random.default_rng(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    customers, _ = build_customers(rng)
    txns = build_transactions(rng, customers)

    customers.to_csv(OUT_DIR / "customers.csv", index=False)
    txns.to_csv(OUT_DIR / "transactions.csv", index=False)
    print(f"wrote {len(customers):,} customers and {len(txns):,} raw txns to {OUT_DIR}")


if __name__ == "__main__":
    main()
