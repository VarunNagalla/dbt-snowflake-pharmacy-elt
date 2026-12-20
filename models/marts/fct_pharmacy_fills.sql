{{ config(materialized='incremental', unique_key='fill_id', on_schema_change='append_new_columns') }}

-- Fact table: one row per fill. Incremental: later runs only process fills newer than what is already loaded.
select *
from {{ ref('int_fills_enriched') }}
{% if is_incremental() %}
where fill_date > (select max(fill_date) from {{ this }})
{% endif %}
