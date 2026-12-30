DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    customer_id TEXT PRIMARY KEY,
    signup_date TEXT NOT NULL,
    city TEXT,
    age INTEGER,
    acquisition_channel TEXT,
    kyc_status TEXT
);

CREATE TABLE transactions (
    txn_id TEXT PRIMARY KEY,
    customer_id TEXT NOT NULL,
    txn_ts TEXT NOT NULL,
    txn_date TEXT NOT NULL,
    txn_month TEXT NOT NULL,
    hour INTEGER,
    weekday TEXT,
    is_weekend INTEGER,
    amount_inr REAL NOT NULL,
    net_amount_inr REAL NOT NULL,
    payment_method TEXT NOT NULL,
    merchant_category TEXT,
    merchant_city TEXT,
    status TEXT NOT NULL,
    failure_reason TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id)
);

CREATE INDEX idx_txn_customer ON transactions(customer_id);
CREATE INDEX idx_txn_month ON transactions(txn_month);
CREATE INDEX idx_txn_status ON transactions(status);
CREATE INDEX idx_txn_date ON transactions(txn_date);
