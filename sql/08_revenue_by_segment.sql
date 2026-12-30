-- revenue concentration by RFM segment
WITH snapshot AS (
    SELECT date('2025-07-01') AS snap
),
base AS (
    SELECT
        t.customer_id,
        CAST(julianday((SELECT snap FROM snapshot)) - julianday(MAX(CASE WHEN t.status = 'success' THEN t.txn_date END)) AS INT) AS recency_days,
        SUM(CASE WHEN t.status = 'success' THEN 1 ELSE 0 END) AS frequency,
        ROUND(SUM(CASE WHEN t.status IN ('success', 'refunded') THEN t.net_amount_inr ELSE 0 END), 2) AS monetary
    FROM transactions t
    GROUP BY t.customer_id
    HAVING SUM(CASE WHEN t.status = 'success' THEN 1 ELSE 0 END) > 0
),
scored AS (
    SELECT
        customer_id,
        monetary,
        6 - NTILE(5) OVER (ORDER BY recency_days) AS r_score,
        NTILE(5) OVER (ORDER BY frequency) AS f_score,
        NTILE(5) OVER (ORDER BY monetary) AS m_score
    FROM base
),
labelled AS (
    SELECT
        customer_id,
        monetary,
        CASE
            WHEN r_score >= 5 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
            WHEN r_score >= 4 AND f_score >= 4 THEN 'Loyal'
            WHEN r_score >= 4 AND f_score BETWEEN 2 AND 3 THEN 'Potential loyalists'
            WHEN r_score >= 4 AND f_score = 1 THEN 'New'
            WHEN r_score = 3 AND f_score >= 3 THEN 'Need attention'
            WHEN r_score = 3 AND f_score <= 2 THEN 'About to sleep'
            WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4 THEN 'Cannot lose'
            WHEN r_score <= 2 AND f_score >= 3 THEN 'At risk'
            WHEN r_score <= 2 AND f_score <= 2 THEN 'Hibernating'
            ELSE 'Others'
        END AS segment
    FROM scored
)
SELECT
    segment,
    COUNT(*) AS customers,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 2) AS customer_share_pct,
    ROUND(SUM(monetary), 2) AS revenue_inr,
    ROUND(100.0 * SUM(monetary) / SUM(SUM(monetary)) OVER (), 2) AS revenue_share_pct,
    ROUND(AVG(monetary), 2) AS avg_revenue_inr
FROM labelled
GROUP BY segment
ORDER BY revenue_inr DESC;
