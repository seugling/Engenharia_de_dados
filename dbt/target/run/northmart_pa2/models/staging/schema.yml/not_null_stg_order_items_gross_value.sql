
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select gross_value
from "northmart_pa2"."staging"."stg_order_items"
where gross_value is null



  
  
      
    ) dbt_internal_test