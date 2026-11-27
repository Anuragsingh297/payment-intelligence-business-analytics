-- ============================================================================
-- 02_failure_diagnostics.sql
-- Transaction Failure Root-Cause & Revenue-at-Risk Diagnostics
-- ============================================================================

-- Q3: Failure Breakdown by Root Cause & Lost Payment Value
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

-- Q4: Failure Rate Heatmap by Payment Method and Checkout Channel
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
