{% macro generate_schema_name(custom_schema_name, node) -%}
    {# O PA1 já criou mart: não usar o nome padrão staging_mart. #}
    {{ custom_schema_name | trim if custom_schema_name else target.schema }}
{%- endmacro %}
