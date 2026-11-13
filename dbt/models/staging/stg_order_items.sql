{{ config(materialized='table') }}

{# A data é obrigatória: cada execução prepara apenas o seu lote. #}
{% set execution_date = var('execution_date') %}
{% set parsed_date = modules.datetime.datetime.strptime(execution_date, '%Y-%m-%d') %}
{% if parsed_date.strftime('%Y-%m-%d') != execution_date %}
    {{ exceptions.raise_compiler_error('execution_date deve usar YYYY-MM-DD') }}
{% endif %}
{% set raw_dir = env_var('PA2_RAW_DIR', '../data/raw/orders') %}

-- Lê exclusivamente as respostas HTTP salvas pela Task 1.
-- Tipos explícitos de entrada evitam inferências diferentes entre lotes.
-- A conversão para os tipos do PA1 acontece abaixo, dentro do dbt.
with pages as (
    select items, filename
    from read_json(
        '{{ raw_dir | replace("'", "''") }}/date={{ execution_date }}/page-*.json',
        format = 'unstructured',
        columns = {
            'items': 'STRUCT(
                order_id VARCHAR,
                order_item_id VARCHAR,
                customer_id VARCHAR,
                product_id VARCHAR,
                seller_id VARCHAR,
                order_status VARCHAR,
                order_purchase_timestamp VARCHAR,
                price VARCHAR,
                freight_value VARCHAR
            )[]'
        },
        filename = true,
        hive_partitioning = false
    )
),
items as (
    select unnest(items) as item, filename as source_file
    from pages
),
typed as (
    select
        nullif(trim(item.order_id), '')::varchar as order_id,
        -- CAST de '1.5' para BIGINT arredonda: um identificador fracionário
        -- deve permanecer inválido, e não virar outro identificador.
        case
            when regexp_full_match(trim(item.order_item_id), '[+-]?[0-9]+')
            then try_cast(trim(item.order_item_id) as bigint)
        end as order_item_id,
        nullif(trim(item.customer_id), '')::varchar as customer_id,
        nullif(trim(item.product_id), '')::varchar as product_id,
        nullif(trim(item.seller_id), '')::varchar as seller_id,
        nullif(lower(trim(item.order_status)), '')::varchar as order_status,
        try_cast(nullif(trim(item.order_purchase_timestamp), '') as timestamp) as purchase_ts,
        try_cast(nullif(trim(item.price), '') as double) as item_price,
        try_cast(nullif(trim(item.freight_value), '') as double) as freight_value,
        source_file
    from items
)
select
    order_id,
    order_item_id,
    customer_id,
    product_id,
    seller_id,
    order_status,
    purchase_ts,
    cast(purchase_ts as date) as purchase_date,
    cast(strftime(purchase_ts, '%Y%m%d') as integer) as date_sk,
    item_price,
    freight_value,
    cast(item_price + freight_value as double) as gross_value,
    -- A API não fornece shipping_limit_date. Não inventar uma data,
    -- nem consultar os CSVs antigos para completar o lote da API.
    cast(null as timestamp) as shipping_limit_ts,
    cast('{{ execution_date }}' as date) as execution_date,
    source_file
from typed
-- Sem DISTINCT, filtros, preenchimento com zero ou joins que eliminem órfãos:
-- defeitos precisam continuar visíveis aos testes da Task 3 antes do mart.
