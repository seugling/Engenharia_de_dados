{% macro keyed_hash(expr) %}
{# HMAC-style keyed digest: SHA-256(secret || unit-separator || value).
   DuckDB 2.0 has sha256() but no hmac(). The secret is injected at compile
   time from the environment and must never be committed. #}
{% set key = env_var('NORTHMART_HASH_KEY', '') %}
{% if key == '' %}
    {{ exceptions.raise_compiler_error(
        "NORTHMART_HASH_KEY is not set. Export it in the OS / secrets manager "
        "before running privacy models. Do not put the key in the repository."
    ) }}
{% endif %}
{% set key_sql = key | replace("'", "''") %}
case
    when {{ expr }} is null then null
    else sha256(concat('{{ key_sql }}', chr(31), {{ expr }}::varchar))
end
{% endmacro %}
