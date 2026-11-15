
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select purchase_ts
from "northmart_pa2"."staging"."stg_order_items"
where purchase_ts is null



  
  
      
    ) dbt_internal_test