{{ config(materialized='table') }}

-- Customer identifiers are keyed-hashed before they leave staging.
-- Zip prefix and city are dropped here so they cannot reach the marts.
-- customer_sk uses the same order as PA1 (row_number over the source id)
-- so the protected dimension still lines up with fact.customer_sk.
with source as (
    select
        customer_id,
        customer_unique_id,
        customer_state
    from {{ source('raw', 'customers') }}
)
select
    row_number() over (order by customer_id) as customer_sk,
    {{ keyed_hash('customer_id') }} as customer_id,
    {{ keyed_hash('customer_unique_id') }} as customer_unique_id,
    nullif(upper(trim(customer_state)), '') as state
from source
