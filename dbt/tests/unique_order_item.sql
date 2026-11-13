-- O grão é o par; order_id sozinho pode repetir legitimamente.
select order_id, order_item_id, count(*) as occurrences
from {{ ref('stg_order_items') }}
group by order_id, order_item_id
having count(*) > 1
