-- A revision identifies one full snapshot. Disagreeing copies are ambiguous.
CREATE TABLE IF NOT EXISTS events (
    arrival INTEGER PRIMARY KEY CHECK (arrival > 0),
    order_id INTEGER NOT NULL CHECK (order_id > 0),
    revision INTEGER NOT NULL CHECK (revision > 0),
    customer TEXT NOT NULL CHECK (length(trim(customer)) > 0),
    sales INTEGER NOT NULL CHECK (sales >= 0),
    profit INTEGER NOT NULL CHECK (profit <= sales)
);

CREATE VIEW IF NOT EXISTS current_orders AS
WITH ranked AS (
    SELECT *, ROW_NUMBER() OVER (
        PARTITION BY order_id ORDER BY revision DESC, arrival DESC
    ) AS position
    FROM events
)
SELECT order_id, revision, customer, sales, profit
FROM ranked WHERE position = 1;

CREATE VIEW IF NOT EXISTS customer_summary AS
SELECT customer, COUNT(*) AS orders, SUM(sales) AS sales, SUM(profit) AS profit,
       ROUND(100.0 * SUM(profit) / NULLIF(SUM(sales), 0), 2) AS margin_pct
FROM current_orders GROUP BY customer;
