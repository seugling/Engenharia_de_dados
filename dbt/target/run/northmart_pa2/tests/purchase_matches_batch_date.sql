
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  -- Regra de negócio: a API de uma data só entrega compras dessa data.
select * from "northmart_pa2"."staging"."stg_order_items"
where purchase_date is distinct from execution_date
   or execution_date is distinct from cast('2018-05-09' as date)
   or cast(purchase_ts as date) is distinct from purchase_date
  
  
      
    ) dbt_internal_test