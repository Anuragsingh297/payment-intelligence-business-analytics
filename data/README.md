# Transaction-Level Dataset Schema

`payment_transactions.csv` contains 25,000 realistic multi-channel digital payment transactions spanning 12 months (`2025-01` to `2025-12`) across 3,500 active customers.

## Schema
- `txn_id` — Unique transaction identifier
- `customer_id` — Unique customer identifier
- `txn_timestamp` — ISO timestamp (`YYYY-MM-DD HH:MM:SS`)
- `payment_method` — `UPI`, `Credit Card`, `Debit Card`, `NetBanking`, `Wallet`, `BNPL`
- `channel` — `Mobile App`, `Web Checkout`, `POS Terminal`
- `merchant_category` — `E-Commerce`, `Food & Dining`, `Travel`, `Utilities`, `Electronics`, `Subscriptions`
- `region` — `North`, `South`, `West`, `East`
- `amount_usd` — Gross transaction value in USD
- `status` — `Success`, `Failed`, `Refunded`
- `failure_reason` — `None`, `Gateway Timeout`, `Insufficient Funds`, `Bank Decline`, `OTP/3DS Timeout`, `Fraud Block`
- `processing_ms` — Payment gateway latency in milliseconds
