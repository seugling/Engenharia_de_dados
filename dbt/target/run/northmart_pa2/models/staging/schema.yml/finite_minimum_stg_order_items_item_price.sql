
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  
select * from "northmart_pa2"."staging"."stg_order_items"
where item_price is not null
  and (not isfinite(item_price) or item_price < 0)

  
  
      
    ) dbt_internal_test