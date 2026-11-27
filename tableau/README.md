# Interactive Tableau BI Dashboard Blueprint

The `tableau/exports/` folder contains five clean, pre-aggregated CSV tables ready to connect directly in **Tableau Desktop / Tableau Public** for the interactive Payment Intelligence dashboard.

## Dashboard Views & KPI Cards
1. **Executive KPI Ribbon:** Total Payment Value (TPV), Total Transaction Volume, Overall Authorization Success Rate (%), Revenue at Risk from Failures, and Average Order Value (AOV).
2. **Growth & Seasonality View (`01_monthly_kpi_growth.csv`):** Dual-axis Monthly TPV bar chart + Transaction Volume trend line with MoM % growth tooltips.
3. **Payment Method Mix (`02_payment_method_performance.csv`):** TPV share, volume share, average ticket size, and latency comparison across UPI, Credit Card, Debit Card, NetBanking, Wallet, and BNPL.
4. **Failure Diagnostics Matrix (`03_failure_root_causes.csv`, `04_method_channel_failures.csv`):** Failure reason Pareto chart + Method × Channel failure rate heatmap with interactive region/category filters.
5. **Customer Segment Intelligence (`05_customer_rfm_segments.csv`):** RFM segment distribution comparing Customer Share % vs. Revenue Share % and average transaction frequency.

## Key Tableau Calculated Fields
- **Success Rate (%):** `SUM(IF [Status] = "Success" THEN 1 ELSE 0 END) / COUNT([Txn Id])`
- **Failed Revenue at Risk:** `SUM(IF [Status] = "Failed" THEN [Amount Usd] ELSE 0 END)`
- **MoM TPV Growth (%):** `(ZN(SUM([Total Payment Value])) - LOOKUP(ZN(SUM([Total Payment Value])), -1)) / ABS(LOOKUP(ZN(SUM([Total Payment Value])), -1))`
