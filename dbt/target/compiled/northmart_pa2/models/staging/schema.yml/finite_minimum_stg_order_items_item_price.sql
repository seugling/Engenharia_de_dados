
select * from "northmart_pa2"."staging"."stg_order_items"
where item_price is not null
  and (not isfinite(item_price) or item_price < 0)
