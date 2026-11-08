# Power BI model guide

Import the normalized output or PostgreSQL `procurement_purchases` table. Keep one row per purchase line in `FactPurchase`, with one-to-many dimensions for date, supplier, product, and category. Use `invoice_date` as the active date relationship; use `year_month` for display.

| Table | Grain | Useful fields |
|---|---|---|
| FactPurchase | One purchase line | invoice_date, supplier, product, category, quantity, unit_price, fx_to_usd, spend_usd |
| DimDate | One calendar day | date, month, month name, quarter, year |
| DimSupplier | One standardized supplier | supplier, supplier_raw (alias audit) |
| DimProduct | One normalized product and unit | product_description, category, unit |

## Starter measures

```DAX
Total Spend USD = SUM(FactPurchase[spend_usd])
Purchase Lines = COUNTROWS(FactPurchase)
Active Suppliers = DISTINCTCOUNT(FactPurchase[supplier])
Average Purchase Line = DIVIDE([Total Spend USD], [Purchase Lines])
Spend Previous Period = CALCULATE([Total Spend USD], DATEADD(DimDate[date], -1, MONTH))
Spend MoM % = DIVIDE([Total Spend USD] - [Spend Previous Period], [Spend Previous Period])
Supplier Spend Share = DIVIDE([Total Spend USD], CALCULATE([Total Spend USD], REMOVEFILTERS(DimSupplier)))
```

## Report pages

1. **Executive overview:** spend, prior-period change, active suppliers, purchase lines, monthly trend, and category mix.
2. **Supplier performance:** spend rank, share, category breadth, supplier filters, and concentration.
3. **Price intelligence:** normalized unit-price distribution by product and supplier; compare only matching product, unit, and specification.
4. **Data quality:** input rows, invalid rows, duplicates, supplier alias normalization, and refresh timestamp.

Mark the date dimension as the model date table. Replace the sample's fixed FX values with an approved dated rate table for financial reporting.
