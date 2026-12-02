{{ config(
    materialized='table',
    schema='mart'
) }}

-- Analytical customer dimension. No source customer_id, unique_id, zip, or city.
-- State is the only remaining location attribute (coarse UF).
select
    customer_sk,
    customer_id,
    customer_unique_id,
    state
from {{ ref('stg_customers') }}
