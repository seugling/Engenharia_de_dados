
select * from "northmart_pa2"."staging"."stg_order_items"
where gross_value is not null
  and (not isfinite(gross_value) or gross_value < 0)
