# Power BI report – Customer 360

**Source:** `output/customer360.db` (SQLite via ODBC) or the CSV exports in `output/`. Table: `customer_360`.

## Measures (DAX)
```DAX
Customers        = COUNTROWS ( customer_360 )
Active MRR       = CALCULATE ( SUM ( customer_360[mrr_eur] ), customer_360[contract_status] = "active" )
MRR at risk      = CALCULATE ( SUM ( customer_360[mrr_eur] ), customer_360[segment] = "At risk (inactive)" )
MRR at risk %    = DIVIDE ( [MRR at risk], [Active MRR] )
Renewals 60d     = CALCULATE ( [Customers], customer_360[contract_status] = "active",
                     customer_360[contract_end] >= DATE ( 2026, 11, 20 ),
                     customer_360[contract_end] <= DATE ( 2026, 11, 20 ) + 60 )
Opt-in rate      = DIVIDE ( CALCULATE ( [Customers], customer_360[newsletter_optin] = 1 ), [Customers] )
```

## Page layout
| Area | Visual |
|---|---|
| Top | KPI cards: Customers · Active MRR · MRR at risk (%) · Renewals 60d · Opt-in rate |
| Left | Bar chart: customers per segment |
| Right | Bar chart: MRR per segment (at risk highlighted) |
| Bottom | Table: renewal list (company, plan, MRR, contract end) |
| Side | Data quality card from `dq_report.json`: duplicates removed, missing e-mails |
