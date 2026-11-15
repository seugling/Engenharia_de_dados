-- Tolerância para a representação DOUBLE mantida do PA1.
select * from "northmart_pa2"."staging"."stg_order_items"
where abs(gross_value - (item_price + freight_value)) > 0.000001