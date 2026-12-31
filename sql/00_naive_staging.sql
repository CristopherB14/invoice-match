-- The first, naive version: exact text match, one row per invoice, no tolerance.
DROP TABLE IF EXISTS invoice_totals;
CREATE TABLE invoice_totals AS
SELECT order_ref AS order_id, 1 AS invoice_count, ROUND(CAST(amount AS REAL), 2) AS invoiced
FROM invoices;

DROP TABLE IF EXISTS credit_totals;
CREATE TABLE credit_totals AS
SELECT order_ref AS order_id, ROUND(CAST(amount AS REAL), 2) AS credited
FROM credit_notes;
