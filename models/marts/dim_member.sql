select
    m.member_id,
    m.plan_code,
    m.state,
    m.birth_year,
    case
        when 2025 - m.birth_year < 18 then '0-17'
        when 2025 - m.birth_year < 45 then '18-44'
        when 2025 - m.birth_year < 65 then '45-64'
        else '65+'
    end as age_band,
    m.effective_date
from {{ ref('stg_members') }} m
