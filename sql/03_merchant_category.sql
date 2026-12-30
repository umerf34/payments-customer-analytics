-- category contribution to successful GMV
WITH cat AS (
    SELECT
        merchant_category,
        COUNT(*) AS success_txns,
        COUNT(DISTINCT customer_id) AS customers,
        ROUND(SUM(amount_inr), 2) AS gmv_inr,
        ROUND(AVG(amount_inr), 2) AS avg_ticket_inr
    FROM transactions
    WHERE status = 'success'
    GROUP BY merchant_category
)
SELECT
    merchant_category,
    success_txns,
    customers,
    gmv_inr,
    avg_ticket_inr,
    ROUND(100.0 * gmv_inr / SUM(gmv_inr) OVER (), 2) AS gmv_share_pct,
    RANK() OVER (ORDER BY gmv_inr DESC) AS gmv_rank
FROM cat
ORDER BY gmv_inr DESC;
