-- Clean the raw fills: standardise ids, cast types, and keep one row per fill_id (the feed re-sends some rows).
with typed as (
    select
        trim(fill_id)                              as fill_id,
        upper(trim(member_id))                     as member_id,
        trim(ndc_code)                             as ndc_code,
        trim(pharmacy_id)                          as pharmacy_id,
        cast(fill_date as date)                    as fill_date,
        cast(days_supply as integer)               as days_supply,
        cast(cast(quantity as double) as integer)  as quantity,
        {{ to_money('ingredient_cost') }}          as ingredient_cost,
        {{ to_money('dispensing_fee') }}           as dispensing_fee,
        {{ to_money('member_copay') }}             as member_copay,
        {{ to_money('plan_paid') }}                as plan_paid
    from {{ source('raw', 'fills') }}
),

deduped as (
    select *, row_number() over (partition by fill_id order by fill_date) as rn
    from typed
)

select * exclude (rn)
from deduped
where rn = 1
