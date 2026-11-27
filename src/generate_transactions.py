"""Generate a realistic 25,000-row multi-channel payment transaction dataset."""

from pathlib import Path
import numpy as np
import pandas as pd

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "payment_transactions.csv"


def build_transaction_dataset(n_txns: int = 25000, n_customers: int = 3500, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)

    # Customer activity weights (Pareto-like distribution for realistic RFM tiers)
    cust_ids = np.array([f"CUST_{i:05d}" for i in range(1, n_customers + 1)])
    cust_weights = rng.pareto(a=1.8, size=n_customers) + 0.3
    cust_weights /= cust_weights.sum()
    chosen_customers = rng.choice(cust_ids, size=n_txns, p=cust_weights)

    # Month distribution with realistic upward growth & Q4 festive surge
    month_probs = np.array([0.068, 0.066, 0.074, 0.076, 0.080, 0.082, 0.084, 0.086, 0.089, 0.096, 0.102, 0.097])
    month_probs /= month_probs.sum()
    months = rng.choice(np.arange(1, 13), size=n_txns, p=month_probs)
    days = rng.integers(1, 29, size=n_txns)
    hours = rng.choice(np.arange(0, 24), size=n_txns, p=[
        0.015, 0.010, 0.008, 0.007, 0.008, 0.012, 0.020, 0.032,
        0.048, 0.060, 0.068, 0.072, 0.075, 0.072, 0.068, 0.064,
        0.062, 0.065, 0.068, 0.064, 0.050, 0.028, 0.014, 0.010,
    ])
    minutes = rng.integers(0, 60, size=n_txns)
    seconds = rng.integers(0, 60, size=n_txns)
    timestamps = [
        f"2025-{m:02d}-{d:02d} {h:02d}:{mi:02d}:{s:02d}"
        for m, d, h, mi, s in zip(months, days, hours, minutes, seconds)
    ]

    methods = rng.choice(
        ["UPI", "Credit Card", "Debit Card", "NetBanking", "Wallet", "BNPL"],
        size=n_txns,
        p=[0.36, 0.25, 0.15, 0.10, 0.09, 0.05],
    )
    channels = rng.choice(["Mobile App", "Web Checkout", "POS Terminal"], size=n_txns, p=[0.58, 0.30, 0.12])
    categories = rng.choice(
        ["E-Commerce", "Food & Dining", "Travel", "Utilities", "Electronics", "Subscriptions"],
        size=n_txns,
        p=[0.30, 0.22, 0.14, 0.13, 0.12, 0.09],
    )
    regions = rng.choice(["North", "South", "West", "East"], size=n_txns, p=[0.30, 0.29, 0.26, 0.15])

    # Ticket size varies realistically by category and payment method
    cat_mean = {
        "E-Commerce": 78, "Food & Dining": 28, "Travel": 210,
        "Utilities": 55, "Electronics": 285, "Subscriptions": 22,
    }
    method_mult = {
        "UPI": 0.72, "Credit Card": 1.45, "Debit Card": 0.95,
        "NetBanking": 1.35, "Wallet": 0.58, "BNPL": 1.55,
    }
    base_amt = np.array([cat_mean[c] * method_mult[m] for c, m in zip(categories, methods)])
    amounts = np.round(np.clip(base_amt * rng.lognormal(0.0, 0.45, size=n_txns), 4.0, 2800.0), 2)

    # Realistic failure rates by payment method & channel (NetBanking & Web OTP timeouts fail higher)
    fail_prob_map = {
        "UPI": 0.048, "Credit Card": 0.072, "Debit Card": 0.095,
        "NetBanking": 0.142, "Wallet": 0.036, "BNPL": 0.088,
    }
    fail_probs = np.array([fail_prob_map[m] for m in methods])
    fail_probs = np.where(channels == "Web Checkout", fail_probs * 1.22, fail_probs)
    fail_probs = np.where((hours >= 19) & (hours <= 21), fail_probs * 1.15, fail_probs)
    fail_probs = np.clip(fail_probs, 0.01, 0.35)

    u = rng.random(n_txns)
    status = np.where(u < fail_probs, "Failed", np.where(u < fail_probs + 0.022, "Refunded", "Success"))

    failure_reasons = np.full(n_txns, "None", dtype=object)
    failed_idx = np.where(status == "Failed")[0]
    reason_pool = ["Gateway Timeout", "Insufficient Funds", "Bank Decline", "OTP/3DS Timeout", "Fraud Block"]
    reason_probs = [0.31, 0.25, 0.21, 0.16, 0.07]
    failure_reasons[failed_idx] = rng.choice(reason_pool, size=len(failed_idx), p=reason_probs)

    # Processing latency (ms) — higher during timeouts and NetBanking
    base_lat = np.array([
        420 if m == "UPI" else 680 if m == "Wallet" else 1150 if m == "Credit Card"
        else 1320 if m == "Debit Card" else 1850 if m == "NetBanking" else 980
        for m in methods
    ], dtype=float)
    latency = base_lat + rng.normal(0, 180, size=n_txns)
    latency = np.where(failure_reasons == "Gateway Timeout", latency + rng.uniform(2200, 4800, size=n_txns), latency)
    latency = np.round(np.clip(latency, 140, 8500), 1)

    df = pd.DataFrame({
        "txn_id": [f"TXN_{i:07d}" for i in range(1, n_txns + 1)],
        "customer_id": chosen_customers,
        "txn_timestamp": timestamps,
        "payment_method": methods,
        "channel": channels,
        "merchant_category": categories,
        "region": regions,
        "amount_usd": amounts,
        "status": status,
        "failure_reason": failure_reasons,
        "processing_ms": latency,
    }).sort_values("txn_timestamp").reset_index(drop=True)

    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(DATA_PATH, index=False)
    return df


if __name__ == "__main__":
    data = build_transaction_dataset()
    print(f"Generated {len(data):,} payment transactions at {DATA_PATH}")
