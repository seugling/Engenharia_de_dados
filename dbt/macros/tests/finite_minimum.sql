{% test finite_minimum(model, column_name, minimum=0) %}
select * from {{ model }}
where {{ column_name }} is not null
  and (not isfinite({{ column_name }}) or {{ column_name }} < {{ minimum }})
{% endtest %}
