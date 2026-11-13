-- Regra de negócio: a API de uma data só entrega compras dessa data.
select * from {{ ref('stg_order_items') }}
where purchase_date is distinct from execution_date
   or execution_date is distinct from cast('{{ var("execution_date") }}' as date)
   or cast(purchase_ts as date) is distinct from purchase_date
