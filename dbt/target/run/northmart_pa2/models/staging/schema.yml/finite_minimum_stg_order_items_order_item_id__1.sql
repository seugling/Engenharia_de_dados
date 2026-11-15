
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
select * from "northmart_pa2"."staging"."stg_order_items"
where order_item_id is not null
  and (not isfinite(order_item_id) or order_item_id < 1)

  
  
      
    ) dbt_internal_test