





-- O dbt usa a fato existente, inclusive na primeira carga após o setup.
-- delete+insert substitui apenas os pares presentes no lote, na mesma
-- transação. Novos itens são inseridos; os demais dias permanecem intactos.
-- Não usamos max(purchase_ts): o backfill também funciona fora de ordem.
select
    cast(d.date_sk as integer) as date_sk,
    cast(c.customer_sk as bigint) as customer_sk,
    cast(p.product_sk as bigint) as product_sk,
    cast(coalesce(s.seller_sk, -1) as bigint) as seller_sk,
    cast(os.order_status_sk as bigint) as order_status_sk,
    i.order_id,
    i.order_item_id,
    i.item_price,
    i.freight_value,
    i.gross_value,
    i.shipping_limit_ts,
    i.purchase_ts
from "northmart_pa2"."staging"."stg_order_items" i
left join "northmart_pa2"."mart"."dim_date" d
    on d.date_sk = i.date_sk
left join "northmart_pa2"."mart"."dim_customer" c
    on c.customer_id = i.customer_id
left join "northmart_pa2"."mart"."dim_product" p
    on p.product_id = i.product_id
left join "northmart_pa2"."mart"."dim_seller" s
    on s.seller_id = i.seller_id
left join "northmart_pa2"."mart"."dim_order_status" os
    on os.order_status = i.order_status
where i.execution_date = date '2018-05-08'
-- LEFT JOIN não descarta itens silenciosamente. A Task 3 deve testar as
-- chaves naturais ANTES deste modelo (inclusive seller_id, cujo fallback
-- -1 preserva a convenção do PA1). unique_key não é teste de unicidade.