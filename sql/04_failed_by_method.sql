-- fail rate by method and month. Useful for spotting bad days later in Python.
SELECT
    txn_month,
    payment_method,
    COUNT(*) AS attempts,
    SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) AS failed_txns,
    ROUND(100.0 * SUM(CASE WHEN status = 'failed' THEN 1 ELSE 0 END) / COUNT(*), 2) AS fail_rate_pct
FROM transactions
GROUP BY txn_month, payment_method
ORDER BY txn_month, payment_method;
