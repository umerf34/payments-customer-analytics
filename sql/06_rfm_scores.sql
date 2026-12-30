-- RFM as of 2025-07-01. Recency uses last successful payment.
-- Monetary nets refunds off successful captures.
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
        recency_days,
        frequency,
        monetary,
        -- lower recency is better, so reverse the ntile
        6 - NTILE(5) OVER (ORDER BY recency_days) AS r_score,
        NTILE(5) OVER (ORDER BY frequency) AS f_score,
        NTILE(5) OVER (ORDER BY monetary) AS m_score
    FROM base
)
SELECT
    customer_id,
    recency_days,
    frequency,
    monetary,
    r_score,
    f_score,
    m_score,
    (r_score + f_score + m_score) AS rfm_sum
FROM scored
ORDER BY rfm_sum DESC, monetary DESC;
