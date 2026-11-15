
select * from "northmart_pa2"."staging"."stg_order_items"
where freight_value is not null
  and (not isfinite(freight_value) or freight_value < 0)
