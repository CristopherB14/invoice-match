-- Normalize what each system calls the same order, and total split invoices.
DROP TABLE IF EXISTS invoice_totals;
CREATE TABLE invoice_totals AS
SELECT norm_ref(order_ref)             AS order_id,
       COUNT(*)                        AS invoice_count,
       ROUND(SUM(CAST(amount AS REAL)), 2) AS invoiced
FROM invoices
GROUP BY norm_ref(order_ref);

DROP TABLE IF EXISTS credit_totals;
CREATE TABLE credit_totals AS
SELECT norm_ref(order_ref)             AS order_id,
       ROUND(SUM(CAST(amount AS REAL)), 2) AS credited
FROM credit_notes
GROUP BY norm_ref(order_ref);
