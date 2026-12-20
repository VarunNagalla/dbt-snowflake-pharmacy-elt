{# Cast a text amount to a 2-decimal number; blanks become null. #}
{% macro to_money(column) -%}
    cast(nullif(trim({{ column }}), '') as decimal(12, 2))
{%- endmacro %}
