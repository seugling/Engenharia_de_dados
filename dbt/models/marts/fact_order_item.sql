{% set execution_date = var('execution_date') %}
{% set parsed_date = modules.datetime.datetime.strptime(execution_date, '%Y-%m-%d') %}
{% if parsed_date.strftime('%Y-%m-%d') != execution_date %}
    {{ exceptions.raise_compiler_error('execution_date deve usar YYYY-MM-DD') }}
{% endif %}

{{ config(
    materialized='incremental',
    schema='mart',
    incremental_strategy='delete+insert',
    unique_key=['order_id', 'order_item_id'],
    on_schema_change='fail',
    full_refresh=false,
    pre_hook="{{ check_staging_batch_date(var('execution_date')) }}"
) }}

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
from {{ ref('stg_order_items') }} i
left join {{ source('pa1', 'dim_date') }} d
    on d.date_sk = i.date_sk
left join {{ source('pa1', 'dim_customer') }} c
    on c.customer_id = i.customer_id
left join {{ source('pa1', 'dim_product') }} p
    on p.product_id = i.product_id
left join {{ source('pa1', 'dim_seller') }} s
    on s.seller_id = i.seller_id
left join {{ source('pa1', 'dim_order_status') }} os
    on os.order_status = i.order_status
where i.execution_date = date '{{ execution_date }}'
-- LEFT JOIN não descarta itens silenciosamente. A Task 3 deve testar as
-- chaves naturais ANTES deste modelo (inclusive seller_id, cujo fallback
-- -1 preserva a convenção do PA1). unique_key não é teste de unicidade.
