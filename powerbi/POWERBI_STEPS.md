# Build the Power BI report

1. Run `python analyze.py`.
2. Power BI Desktop > Get data > Text/CSV > load `output/sales_clean.csv` and `output/anomalies.csv`.
3. Check that `order_date` has the Date type.
4. Create these measures on `sales_clean` (New measure, one at a time):

```
Total Revenue = SUM(sales_clean[revenue])
Total Profit = SUM(sales_clean[profit])
Profit Margin % = DIVIDE([Total Profit], [Total Revenue])
Total Orders = DISTINCTCOUNT(sales_clean[order_id])
Avg Order Value = DIVIDE([Total Revenue], [Total Orders])
Units Sold = SUM(sales_clean[units])
Flagged Records = COUNTROWS(anomalies)
```

5. Add visuals:
   - Cards: the measures above
   - Line chart: order_date (month) vs Total Revenue
   - Bar charts: region and category vs Total Revenue / Total Profit
   - Table: order_id, region, category, revenue, profit, reason (from `anomalies`)
   - Slicers: region, category
6. Save as `powerbi/dashboard.pbix`, take a screenshot, and add it to the README.

Slicers filter `sales_clean` only. To filter the anomaly table too, relate the two tables on `order_id`.
