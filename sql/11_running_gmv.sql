-- running GMV and month-on-month change
WITH monthly AS (
    SELECT
        txn_month,
        ROUND(SUM(CASE WHEN status = 'success' THEN amount_inr ELSE 0 END), 2) AS gmv_inr
    FROM transactions
    GROUP BY txn_month
)
SELECT
    txn_month,
    gmv_inr,
    ROUND(SUM(gmv_inr) OVER (ORDER BY txn_month), 2) AS running_gmv_inr,
    ROUND(
        gmv_inr - LAG(gmv_inr) OVER (ORDER BY txn_month),
        2
    ) AS mom_gmv_chg,
    ROUND(
        100.0 * (gmv_inr - LAG(gmv_inr) OVER (ORDER BY txn_month))
        / LAG(gmv_inr) OVER (ORDER BY txn_month),
        2
    ) AS mom_gmv_pct
FROM monthly
ORDER BY txn_month;
