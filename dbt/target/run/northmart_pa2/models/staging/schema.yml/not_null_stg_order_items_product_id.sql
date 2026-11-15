
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
    
    



select product_id
from "northmart_pa2"."staging"."stg_order_items"
where product_id is null



  
  
      
    ) dbt_internal_test