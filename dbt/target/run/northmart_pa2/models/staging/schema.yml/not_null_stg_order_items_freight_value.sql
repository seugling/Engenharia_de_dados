
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select freight_value
from "northmart_pa2"."staging"."stg_order_items"
where freight_value is null



  
  
      
    ) dbt_internal_test