{{ config(materialized='table') }}

-- Scores and timestamps only. review_comment_title and
-- review_comment_message are free text and are never selected.
select
    review_id,
    order_id,
    review_score,
    review_creation_date,
    review_answer_timestamp
from {{ source('raw', 'order_reviews') }}
