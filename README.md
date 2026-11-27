# Payment Intelligence & Business Performance Analytics

An end-to-end **SQL, Python, and Tableau Business Intelligence** analytics project examining 25,000+ transaction-level payment records to track **Total Payment Value (TPV)**, diagnose **payment failure bottlenecks**, evaluate **RFM customer segment KPIs**, and surface actionable payment optimization recommendations.

## Key Business Insights & Findings
- **Payment Mix & Growth Trends:** Analyzed 12 months of multi-channel payment flows across **UPI, Credit Card, Debit Card, NetBanking, Wallet, and BNPL**. While **UPI leads transaction volume**, **Credit Cards drive the highest Total Payment Value (TPV)** due to ~2× larger average ticket sizes.
- **Transaction Failure Diagnostics:** Uncovered that **NetBanking and Web Checkout flows experience the highest authorization failure rates**, with **Gateway Timeouts** and **OTP/3DS Timeouts** representing the largest controllable sources of lost revenue—particularly during evening peak traffic (7 PM–9 PM).
- **RFM Customer Segmentation:** Used SQL CTEs and `NTILE()` window functions to segment 3,500+ customers into **Champions, Loyal Regulars, Promising New, At-Risk High Value, and Dormant** cohorts, showing that top tiers contribute a disproportionate share of recurring TPV.

## Strategic Business Recommendations
1. **Smart Payment Routing & Automatic Retry Logic:** Route peak-hour NetBanking and high-value card flows through secondary backup gateways when latency exceeds 2,500 ms to recover timeout-driven drop-offs.
2. **Promote Frictionless Native Checkout:** Nudge repeat Web Checkout users toward one-tap UPI / saved tokenized cards to reduce OTP/3DS friction and lift authorization success rates.
3. **Targeted Win-Back for At-Risk High-Value Customers:** Deploy personalized fee waivers or cashback nudges for the `At-Risk High Value` RFM segment before churn becomes permanent.

## Tech Stack
- **SQL:** CTEs, Window Functions (`LAG()`, `NTILE()`), Funnel/Failure Aggregations (`sql/`)
- **Python:** Pandas, NumPy, SQLite3, Matplotlib, Seaborn, Jupyter Notebook (`src/`, `notebooks/`)
- **BI & Visualization:** Tableau-ready data marts, KPI specifications & calculated fields (`tableau/`)

## Project Structure
~~~text
payment-intelligence-business-analytics/
├── data/
│   ├── README.md                            # Transaction schema documentation
│   └── payment_transactions.csv             # 25,000-row multi-channel payment dataset
├── sql/
│   ├── 01_payment_kpi_summary.sql           # Monthly TPV, MoM growth & payment method KPIs
│   ├── 02_failure_diagnostics.sql           # Root-cause failure & Method × Channel analysis
│   └── 03_customer_segmentation_rfm.sql     # RFM scoring & segment-level KPI rollup
├── src/
│   ├── generate_transactions.py             # Reproducible transaction data generator
│   └── run_analytics.py                     # SQL executor, KPI exporter & chart builder
├── tableau/
│   ├── README.md                            # Tableau dashboard architecture & calculated fields
│   └── exports/                             # Clean CSV data marts for Tableau ingestion
├── notebooks/
│   └── payment_eda_segmentation.ipynb       # Exploratory analysis & segmentation notebook
├── reports/
│   ├── kpi_summary.json                     # Executive KPI snapshot
│   ├── tables/                              # Exported SQL query result CSVs
│   └── figures/                             # Growth, method mix, failure heatmap & RFM plots
└── requirements.txt
~~~

## How to Run Locally
~~~bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Generate transactions, run SQL KPIs & export charts + Tableau marts
python3 -m src.run_analytics
~~~

## Author
**Anurag Singh** — B.Tech, IIT (BHU) Varanasi
