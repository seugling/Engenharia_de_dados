
    
    

with child as (
    select order_status as from_field
    from "northmart_pa2"."staging"."stg_order_items"
    where order_status is not null
),

parent as (
    select order_status as to_field
    from "northmart_pa2"."mart"."dim_order_status"
)

select
    from_field

from child
left join parent
    on child.from_field = parent.to_field

where parent.to_field is null


