
    
    select
      count(*) as failures,
      count(*) != 0 as should_warn,
      count(*) != 0 as should_error
    from (
      
    
  -- Todos os itens de um pedido pertencem ao mesmo cliente e à mesma compra.
-- Produto, vendedor, preço e frete podem variar entre os itens.
select order_id
from "northmart_pa2"."staging"."stg_order_items"
group by order_id
having count(distinct customer_id) > 1
    or count(distinct purchase_ts) > 1
    or count(distinct order_status) > 1
  
  
      
    ) dbt_internal_test