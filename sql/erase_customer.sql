-- PA3 Part A Task 3 — erase one customer from DuckDB raw / staging / marts.
--
-- src/erase_customer.py sets:
--   SET VARIABLE target_customer_id   = '<source customer_id>';
--   SET VARIABLE target_customer_hash = '<keyed hash or empty>';
-- and creates temp tables:
--   _erase_customer_sk(customer_sk)
--   _erase_order_id(order_id)
-- then runs this file. Missing tables are skipped by the runner.
--
-- Children first. Idempotent: a second run deletes zero extra rows.

DELETE FROM mart.fact_order_item
WHERE customer_sk IN (SELECT customer_sk FROM _erase_customer_sk);

DELETE FROM staging.stg_order_items
WHERE customer_id = getvariable('target_customer_id')
   OR order_id IN (SELECT order_id FROM _erase_order_id);

DELETE FROM staging.stg_order_reviews
WHERE order_id IN (SELECT order_id FROM _erase_order_id);

DELETE FROM staging.stg_customers
WHERE customer_sk IN (SELECT customer_sk FROM _erase_customer_sk)
   OR (
        getvariable('target_customer_hash') <> ''
        AND customer_id = getvariable('target_customer_hash')
      );

DELETE FROM mart.dim_customer_anon
WHERE customer_sk IN (SELECT customer_sk FROM _erase_customer_sk)
   OR (
        getvariable('target_customer_hash') <> ''
        AND customer_id = getvariable('target_customer_hash')
      );

DELETE FROM mart.dim_customer
WHERE customer_id = getvariable('target_customer_id')
   OR customer_sk IN (SELECT customer_sk FROM _erase_customer_sk);

DELETE FROM raw.order_items
WHERE order_id IN (SELECT order_id FROM _erase_order_id);

DELETE FROM raw.order_payments
WHERE order_id IN (SELECT order_id FROM _erase_order_id);

DELETE FROM raw.order_reviews
WHERE order_id IN (SELECT order_id FROM _erase_order_id);

DELETE FROM raw.orders
WHERE customer_id = getvariable('target_customer_id')
   OR order_id IN (SELECT order_id FROM _erase_order_id);

DELETE FROM raw.customers
WHERE customer_id = getvariable('target_customer_id');
