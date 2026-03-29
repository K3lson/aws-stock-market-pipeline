-- ──────────────────────────────────────────────
-- Athena SQL Queries — Stock Market Analytics
-- Run these in the Amazon Athena console after
-- setting up your Glue Data Catalog table.
-- ──────────────────────────────────────────────

-- 1. Count total events per ticker
SELECT ticker, COUNT(*) AS total_events
FROM processed_processed
GROUP BY ticker
ORDER BY total_events DESC;


-- 2. Average, min and max price per ticker
SELECT
    ticker,
    ROUND(AVG(price), 2) AS avg_price,
    ROUND(MIN(price), 2) AS min_price,
    ROUND(MAX(price), 2) AS max_price
FROM processed_processed
GROUP BY ticker
ORDER BY avg_price DESC;


-- 3. Top 20 biggest price movements
SELECT ticker, price, change_pct, timestamp
FROM processed_processed
ORDER BY ABS(change_pct) DESC
LIMIT 20;


-- 4. Count of positive vs negative price moves
SELECT
    CASE WHEN change_pct > 0 THEN 'Positive' ELSE 'Negative' END AS direction,
    COUNT(*) AS count
FROM processed_processed
GROUP BY
    CASE WHEN change_pct > 0 THEN 'Positive' ELSE 'Negative' END;


-- 5. Hourly breakdown of events (useful for time-series in QuickSight)
SELECT
    DATE_TRUNC('hour', CAST(timestamp AS TIMESTAMP)) AS hour,
    ticker,
    COUNT(*) AS event_count,
    ROUND(AVG(ABS(change_pct)), 2) AS avg_abs_change
FROM processed_processed
GROUP BY
    DATE_TRUNC('hour', CAST(timestamp AS TIMESTAMP)),
    ticker
ORDER BY hour DESC, ticker;
