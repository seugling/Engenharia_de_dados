
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select order_status
from "northmart_pa2"."staging"."stg_order_items"
where order_status is null



  
  
      
    ) dbt_internal_test