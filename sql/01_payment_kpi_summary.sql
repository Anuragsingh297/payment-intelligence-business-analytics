-- ============================================================================
-- 01_payment_kpi_summary.sql
-- Executive Payment KPIs, Monthly Growth Trends & Channel Mix
-- Compatible with MySQL 8+, PostgreSQL, and SQLite 3
-- ============================================================================

-- Q1: Monthly Transaction Volume, Payment Value (TPV), Success Rate & MoM Growth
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

-- Q2: Performance Breakdown by Payment Method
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
