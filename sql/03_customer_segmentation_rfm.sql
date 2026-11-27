-- ============================================================================
-- 03_customer_segmentation_rfm.sql
-- Customer RFM Segmentation & Segment-Level Business KPIs
-- ============================================================================

WITH customer_base AS (
    SELECT
        customer_id,
        COUNT(*) AS frequency,
        ROUND(SUM(amount_usd), 2) AS monetary_value,
        ROUND(AVG(amount_usd), 2) AS avg_order_value,
        MAX(SUBSTR(txn_timestamp, 1, 10)) AS last_txn_date,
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
