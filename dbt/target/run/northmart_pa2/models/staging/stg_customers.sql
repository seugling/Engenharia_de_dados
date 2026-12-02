
    

    create  table
      "northmart_pa2"."staging"."stg_customers__dbt_tmp"
  
    
    as (
      

-- Customer identifiers are keyed-hashed before they leave staging.
-- Zip prefix and city are dropped here so they cannot reach the marts.
-- customer_sk uses the same order as PA1 (row_number over the source id)
-- so the protected dimension still lines up with fact.customer_sk.
with source as (
    select
        customer_id,
        customer_unique_id,
        customer_state
    from "northmart_pa2"."raw"."customers"
)
select
    row_number() over (order by customer_id) as customer_sk,
    




case
    when customer_id is null then null
    else sha256(concat('monalise_louvre', chr(31), customer_id::varchar))
end
 as customer_id,
    




case
    when customer_unique_id is null then null
    else sha256(concat('monalise_louvre', chr(31), customer_unique_id::varchar))
end
 as customer_unique_id,
    nullif(upper(trim(customer_state)), '') as state
from source
    );
    
  