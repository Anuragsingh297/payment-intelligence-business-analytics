"""Execute SQL analytics, Python EDA, RFM segmentation, and export Tableau & report assets."""

import json
import sqlite3
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns

from src.generate_transactions import DATA_PATH, build_transaction_dataset

ROOT_DIR = Path(__file__).resolve().parents[1]
TABLES_DIR = ROOT_DIR / "reports" / "tables"
FIGURES_DIR = ROOT_DIR / "reports" / "figures"
TABLEAU_DIR = ROOT_DIR / "tableau" / "exports"


def main() -> None:
    TABLES_DIR.mkdir(parents=True, exist_ok=True)
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    TABLEAU_DIR.mkdir(parents=True, exist_ok=True)

    df = pd.read_csv(DATA_PATH) if DATA_PATH.exists() else build_transaction_dataset()

    conn = sqlite3.connect(":memory:")
    df.to_sql("payment_transactions", conn, if_exists="replace", index=False)

    queries = {
        "01_monthly_kpi_growth": """
            WITH monthly_metrics AS (
                SELECT
                    SUBSTR(txn_timestamp, 1, 7) AS txn_month,
                    COUNT(*) AS total_txns,
                    SUM(CASE WHEN status = 'Success' THEN 1 ELSE 0 END) AS successful_txns,
                    SUM(CASE WHEN status = 'Failed' THEN 1 ELSE 0 END) AS failed_txns,
                    ROUND(SUM(CASE WHEN status = 'Success' THEN amount_usd ELSE 0 END), 2) AS total_payment_value,
                    ROUND(AVG(CASE WHEN status = 'Success' THEN amount_usd END), 2) AS avg_ticket_size,
                    COUNT(DISTINCT customer_id) AS active_customers
                FROM payment_transactions
                GROUP BY SUBSTR(txn_timestamp, 1, 7)
            )
            SELECT
                txn_month,
                total_txns,
                successful_txns,
                ROUND(100.0 * successful_txns / total_txns, 2) AS success_rate_pct,
                total_payment_value,
                avg_ticket_size,
                active_customers,
                ROUND(
                    100.0 * (total_payment_value - LAG(total_payment_value) OVER (ORDER BY txn_month))
                    / NULLIF(LAG(total_payment_value) OVER (ORDER BY txn_month), 0),
                    2
                ) AS mom_tpv_growth_pct
            FROM monthly_metrics
            ORDER BY txn_month;
        """,
        "02_payment_method_performance": """
            SELECT
                payment_method,
                COUNT(*) AS total_txns,
                ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM payment_transactions), 2) AS volume_share_pct,
                ROUND(SUM(CASE WHEN status = 'Success' THEN amount_usd ELSE 0 END), 2) AS successful_tpv,
                ROUND(AVG(CASE WHEN status = 'Success' THEN amount_usd END), 2) AS avg_order_value,
                ROUND(100.0 * SUM(CASE WHEN status = 'Success' THEN 1 ELSE 0 END) / COUNT(*), 2) AS success_rate_pct,
                ROUND(AVG(processing_ms), 1) AS avg_latency_ms
            FROM payment_transactions
            GROUP BY payment_method
            ORDER BY successful_tpv DESC;
        """,
        "03_failure_root_causes": """
            SELECT
                failure_reason,
                COUNT(*) AS failed_txns,
                ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM payment_transactions WHERE status = 'Failed'), 2) AS share_of_failures_pct,
                ROUND(SUM(amount_usd), 2) AS revenue_at_risk_usd,
                ROUND(AVG(processing_ms), 1) AS avg_latency_ms
            FROM payment_transactions
            WHERE status = 'Failed'
            GROUP BY failure_reason
            ORDER BY failed_txns DESC;
        """,
        "04_method_channel_failures": """
            SELECT
                payment_method,
                channel,
                COUNT(*) AS total_txns,
                SUM(CASE WHEN status = 'Failed' THEN 1 ELSE 0 END) AS failed_txns,
                ROUND(100.0 * SUM(CASE WHEN status = 'Failed' THEN 1 ELSE 0 END) / COUNT(*), 2) AS failure_rate_pct,
                ROUND(SUM(CASE WHEN status = 'Failed' THEN amount_usd ELSE 0 END), 2) AS failed_value_usd
            FROM payment_transactions
            GROUP BY payment_method, channel
            ORDER BY failure_rate_pct DESC;
        """,
        "05_customer_rfm_segments": """
            WITH customer_base AS (
                SELECT
                    customer_id,
                    COUNT(*) AS frequency,
                    ROUND(SUM(amount_usd), 2) AS monetary_value,
                    ROUND(AVG(amount_usd), 2) AS avg_order_value,
                    CAST(julianday('2026-01-01') - julianday(MAX(SUBSTR(txn_timestamp, 1, 10))) AS INTEGER) AS recency_days
                FROM payment_transactions
                WHERE status = 'Success'
                GROUP BY customer_id
            ),
            rfm_scores AS (
                SELECT
                    customer_id,
                    recency_days,
                    frequency,
                    monetary_value,
                    avg_order_value,
                    NTILE(4) OVER (ORDER BY recency_days DESC) AS r_score,
                    NTILE(4) OVER (ORDER BY frequency ASC) AS f_score,
                    NTILE(4) OVER (ORDER BY monetary_value ASC) AS m_score
                FROM customer_base
            ),
            segmented AS (
                SELECT
                    *,
                    CASE
                        WHEN r_score >= 3 AND f_score >= 3 AND m_score >= 3 THEN 'Champions'
                        WHEN f_score >= 3 AND m_score >= 2 THEN 'Loyal Regulars'
                        WHEN r_score >= 3 AND f_score <= 2 THEN 'Promising New'
                        WHEN r_score <= 2 AND m_score >= 3 THEN 'At-Risk High Value'
                        ELSE 'Dormant / Low Engagement'
                    END AS customer_segment
                FROM rfm_scores
            )
            SELECT
                customer_segment,
                COUNT(*) AS customer_count,
                ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM segmented), 2) AS customer_share_pct,
                ROUND(SUM(monetary_value), 2) AS segment_tpv_usd,
                ROUND(100.0 * SUM(monetary_value) / (SELECT SUM(monetary_value) FROM segmented), 2) AS revenue_share_pct,
                ROUND(AVG(frequency), 2) AS avg_txns_per_customer,
                ROUND(AVG(avg_order_value), 2) AS avg_ticket_usd,
                ROUND(AVG(recency_days), 1) AS avg_recency_days
            FROM segmented
            GROUP BY customer_segment
            ORDER BY segment_tpv_usd DESC;
        """,
    }

    results = {}
    for name, q in queries.items():
        res = pd.read_sql_query(q, conn)
        res.to_csv(TABLES_DIR / f"{name}.csv", index=False)
        res.to_csv(TABLEAU_DIR / f"{name}.csv", index=False)
        results[name] = res
    conn.close()

    # Executive Summary JSON
    success_df = df[df["status"] == "Success"]
    failed_df = df[df["status"] == "Failed"]
    kpi_summary = {
        "total_transactions": int(len(df)),
        "unique_customers": int(df["customer_id"].nunique()),
        "total_payment_value_usd": round(float(success_df["amount_usd"].sum()), 2),
        "overall_success_rate_pct": round(float(len(success_df) / len(df) * 100), 2),
        "overall_failure_rate_pct": round(float(len(failed_df) / len(df) * 100), 2),
        "revenue_lost_to_failures_usd": round(float(failed_df["amount_usd"].sum()), 2),
        "avg_ticket_size_usd": round(float(success_df["amount_usd"].mean()), 2),
        "top_payment_method_by_tpv": str(results["02_payment_method_performance"].iloc[0]["payment_method"]),
        "top_failure_reason": str(results["03_failure_root_causes"].iloc[0]["failure_reason"]),
    }
    with open(ROOT_DIR / "reports" / "kpi_summary.json", "w", encoding="utf-8") as f:
        json.dump(kpi_summary, f, indent=2)

    print("\n=== EXECUTIVE PAYMENT KPI SUMMARY ===")
    for k, v in kpi_summary.items():
        print(f"  {k}: {v}")

    # Visualizations
    sns.set_theme(style="whitegrid")

    # Chart 1: Monthly TPV & Transaction Growth Trend
    monthly = results["01_monthly_kpi_growth"]
    fig, ax1 = plt.subplots(figsize=(10.5, 4.8))
    ax1.bar(monthly["txn_month"], monthly["total_payment_value"] / 1e3, color="#2563eb", alpha=0.82, label="Total Payment Value ($K)")
    ax1.set_ylabel("Total Payment Value ($ Thousands)", color="#1d4ed8", fontweight="bold")
    ax1.tick_params(axis="x", rotation=40)
    ax2 = ax1.twinx()
    ax2.plot(monthly["txn_month"], monthly["total_txns"], color="#f59e0b", marker="o", linewidth=2.3, label="Transaction Volume")
    ax2.set_ylabel("Transaction Volume", color="#b45309", fontweight="bold")
    ax2.grid(False)
    plt.title("Monthly Payment Value (TPV) & Transaction Volume Growth Trend (2025)", fontsize=12, fontweight="bold")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "monthly_payment_growth_trend.png", dpi=150)
    plt.close()

    # Chart 2: Payment Method Performance (TPV & Success Rate)
    pm = results["02_payment_method_performance"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6))
    sns.barplot(x="successful_tpv", y="payment_method", data=pm, hue="payment_method", legend=False, palette="viridis", ax=axes[0])
    axes[0].set_title("Successful Payment Value (USD) by Method")
    axes[0].set_xlabel("Total Payment Value (USD)")

    sns.barplot(x="success_rate_pct", y="payment_method", data=pm.sort_values("success_rate_pct", ascending=False), hue="payment_method", legend=False, palette="crest", ax=axes[1])
    axes[1].set_title("Authorization Success Rate (%) by Method")
    axes[1].set_xlabel("Success Rate (%)")
    axes[1].set_xlim(75, 100)
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "payment_method_performance.png", dpi=150)
    plt.close()

    # Chart 3: Failure Root-Cause & Method × Channel Failure Heatmap
    fail_rc = results["03_failure_root_causes"]
    heat_df = results["04_method_channel_failures"].pivot(index="payment_method", columns="channel", values="failure_rate_pct")
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
    sns.barplot(x="revenue_at_risk_usd", y="failure_reason", data=fail_rc, hue="failure_reason", legend=False, palette="Reds_r", ax=axes[0])
    axes[0].set_title("Revenue at Risk (USD) by Failure Root Cause")
    axes[0].set_xlabel("Failed Transaction Value (USD)")

    sns.heatmap(heat_df, annot=True, fmt=".1f", cmap="YlOrRd", ax=axes[1])
    axes[1].set_title("Failure Rate (%) Heatmap: Method × Channel")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "payment_failure_diagnostics.png", dpi=150)
    plt.close()

    # Chart 4: Customer RFM Segment Revenue Share & Engagement KPIs
    seg = results["05_customer_rfm_segments"]
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.8))
    sns.barplot(x="revenue_share_pct", y="customer_segment", data=seg, hue="customer_segment", legend=False, palette="mako", ax=axes[0])
    axes[0].set_title("Share of Total Payment Value (%) by RFM Segment")
    axes[0].set_xlabel("Revenue Share (%)")

    sns.barplot(x="avg_txns_per_customer", y="customer_segment", data=seg, hue="customer_segment", legend=False, palette="flare", ax=axes[1])
    axes[1].set_title("Avg. Successful Transactions per Customer by Segment")
    axes[1].set_xlabel("Avg. Transactions / Customer")
    plt.tight_layout()
    plt.savefig(FIGURES_DIR / "customer_segment_kpis.png", dpi=150)
    plt.close()

    print(f"Saved Tableau exports to {TABLEAU_DIR} and BI charts to {FIGURES_DIR}")


if __name__ == "__main__":
    main()
