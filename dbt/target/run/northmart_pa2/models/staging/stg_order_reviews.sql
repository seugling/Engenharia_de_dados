
    

    create  table
      "northmart_pa2"."staging"."stg_order_reviews__dbt_tmp"
  
    
    as (
      

-- Scores and timestamps only. review_comment_title and
-- review_comment_message are free text and are never selected.
select
    review_id,
    order_id,
    review_score,
    review_creation_date,
    review_answer_timestamp
from "northmart_pa2"."raw"."order_reviews"
    );
    
  