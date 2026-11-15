
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  -- Tolerância para a representação DOUBLE mantida do PA1.
select * from "northmart_pa2"."staging"."stg_order_items"
where abs(gross_value - (item_price + freight_value)) > 0.000001
  
  
      
    ) dbt_internal_test