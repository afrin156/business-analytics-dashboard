-- name: monthly_trend
SELECT strftime('%Y-%m', order_date) AS month,
       COUNT(*) AS orders,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(SUM(profit), 2) AS profit
FROM sales GROUP BY month ORDER BY month;

-- name: region_performance
SELECT region,
       COUNT(*) AS orders,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(SUM(profit), 2) AS profit,
       ROUND(100.0 * SUM(profit) / SUM(revenue), 2) AS margin_pct
FROM sales GROUP BY region ORDER BY revenue DESC;

-- name: category_performance
SELECT category,
       SUM(units) AS units,
       ROUND(SUM(revenue), 2) AS revenue,
       ROUND(SUM(profit), 2) AS profit,
       ROUND(100.0 * SUM(profit) / SUM(revenue), 2) AS margin_pct
FROM sales GROUP BY category ORDER BY revenue DESC;
