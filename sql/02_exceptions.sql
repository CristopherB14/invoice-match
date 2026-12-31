-- One row per real problem. :tolerance is the accepted rounding difference.
DROP TABLE IF EXISTS exceptions;
CREATE TABLE exceptions AS
SELECT o.order_id, 'MISSING_INVOICE' AS rule, CAST(o.total AS REAL) AS expected, 0.0 AS actual
FROM orders o LEFT JOIN invoice_totals i ON i.order_id = o.order_id
WHERE o.status = 'paid' AND i.order_id IS NULL

UNION ALL
SELECT o.order_id, 'AMOUNT_MISMATCH', CAST(o.total AS REAL), i.invoiced
FROM orders o JOIN invoice_totals i ON i.order_id = o.order_id
WHERE o.status = 'paid' AND ABS(CAST(o.total AS REAL) - i.invoiced) > :tolerance

UNION ALL
SELECT o.order_id, 'CANCELLED_WITHOUT_CREDIT_NOTE', i.invoiced, COALESCE(c.credited, 0.0)
FROM orders o
JOIN invoice_totals i ON i.order_id = o.order_id
LEFT JOIN credit_totals c ON c.order_id = o.order_id
WHERE o.status = 'cancelled' AND ABS(i.invoiced - COALESCE(c.credited, 0.0)) > :tolerance

UNION ALL
SELECT i.order_id, 'INVOICE_WITHOUT_ORDER', 0.0, i.invoiced
FROM invoice_totals i LEFT JOIN orders o ON o.order_id = i.order_id
WHERE o.order_id IS NULL;
