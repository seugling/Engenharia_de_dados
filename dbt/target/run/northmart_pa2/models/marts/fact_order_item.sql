
        
            delete from "northmart_pa2"."mart"."fact_order_item" as DBT_INCREMENTAL_TARGET
            using "fact_order_item__dbt_tmp20261114222435652849"
            where (
                
                    "fact_order_item__dbt_tmp20261114222435652849".order_id = DBT_INCREMENTAL_TARGET.order_id
                    and 
                
                    "fact_order_item__dbt_tmp20261114222435652849".order_item_id = DBT_INCREMENTAL_TARGET.order_item_id
                    
                
                
            );
        
    

    insert into "northmart_pa2"."mart"."fact_order_item" ("date_sk", "customer_sk", "product_sk", "seller_sk", "order_status_sk", "order_id", "order_item_id", "item_price", "freight_value", "gross_value", "shipping_limit_ts", "purchase_ts")
    (
        select "date_sk", "customer_sk", "product_sk", "seller_sk", "order_status_sk", "order_id", "order_item_id", "item_price", "freight_value", "gross_value", "shipping_limit_ts", "purchase_ts"
        from "fact_order_item__dbt_tmp20261114222435652849"
    )
  