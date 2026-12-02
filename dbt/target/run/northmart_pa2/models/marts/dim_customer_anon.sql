
    

    create  table
      "northmart_pa2"."mart"."dim_customer_anon__dbt_tmp"
  
    
    as (
      

-- Analytical customer dimension. No source customer_id, unique_id, zip, or city.
-- State is the only remaining location attribute (coarse UF).
select
    customer_sk,
    customer_id,
    customer_unique_id,
    state
from "northmart_pa2"."staging"."stg_customers"
    );
    
  