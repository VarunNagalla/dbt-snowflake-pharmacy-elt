select
    upper(trim(member_id))           as member_id,
    plan_code,
    cast(birth_year as integer)      as birth_year,
    state,
    cast(effective_date as date)     as effective_date
from {{ source('raw', 'members') }}
