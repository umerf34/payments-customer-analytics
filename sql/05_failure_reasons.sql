-- top failure reasons overall
SELECT
    payment_method,
    failure_reason,
    COUNT(*) AS failed_txns,
    ROUND(
        100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY payment_method),
        2
    ) AS pct_of_method_fails
FROM transactions
WHERE status = 'failed'
GROUP BY payment_method, failure_reason
ORDER BY payment_method, failed_txns DESC;
