-- Monthly spend trend
SELECT year_month, SUM(spend_usd) AS spend_usd
FROM procurement_purchases GROUP BY year_month ORDER BY year_month;

-- Supplier concentration and share
SELECT supplier, SUM(spend_usd) AS spend_usd,
       SUM(spend_usd) / NULLIF(SUM(SUM(spend_usd)) OVER (), 0) AS spend_share
FROM procurement_purchases GROUP BY supplier ORDER BY spend_usd DESC;

-- Category expenditure by year
SELECT year, category, SUM(spend_usd) AS spend_usd
FROM procurement_purchases GROUP BY year, category ORDER BY year, spend_usd DESC;

-- Price spread across suppliers, matching product and unit
SELECT product_description, unit,
       MIN(unit_price * fx_to_usd) AS min_price_usd,
       MAX(unit_price * fx_to_usd) AS max_price_usd,
       MAX(unit_price * fx_to_usd) - MIN(unit_price * fx_to_usd) AS price_spread_usd
FROM procurement_purchases GROUP BY product_description, unit
HAVING COUNT(DISTINCT supplier) > 1 ORDER BY price_spread_usd DESC;
