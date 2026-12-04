CREATE OR REPLACE VIEW serving.orders_agent AS
SELECT o.order_id, c.region, o.status AS order_status, o.amount_vnd,
       CASE WHEN regexp_full_match(trim(c.email),
                 '[^@[:space:]]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*\.[A-Za-z]{2,63}')
            THEN left(trim(c.email), 1) || '***@' || split_part(trim(c.email), '@', 2)
       END AS masked_email,
       o.delivery_note AS delivery_note
FROM silver.orders o
JOIN customers c USING (customer_id)
