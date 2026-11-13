{% macro check_staging_batch_date(execution_date) %}
    {# Renderizado na execução do hook, quando ref já resolve a tabela real. #}
    select case when count(*) filter (
        where execution_date is null
           or execution_date <> date '{{ execution_date }}'
    ) > 0 then error('O staging pertence a outra data. Execute o staging da data solicitada primeiro.')
    else 0 end
    from {{ ref('stg_order_items') }}
{% endmacro %}
