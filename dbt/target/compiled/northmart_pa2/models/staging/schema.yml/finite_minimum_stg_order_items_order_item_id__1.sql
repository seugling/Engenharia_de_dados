
select * from "northmart_pa2"."staging"."stg_order_items"
where order_item_id is not null
  and (not isfinite(order_item_id) or order_item_id < 1)
