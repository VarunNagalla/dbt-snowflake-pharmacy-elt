-- Medication adherence for maintenance drugs: proportion of days covered (PDC) per member and therapeutic class.
-- Period = first fill to 31 Dec 2025. PDC >= 0.80 is the usual "adherent" threshold.
-- Simplified PDC: days supplied (capped at the period length) / days in period.
with per_class as (
    select
        member_id,
        therapeutic_class,
        min(fill_date)                                   as first_fill_date,
        count(*)                                         as fills,
        sum(days_supply)                                 as days_supplied
    from {{ ref('fct_pharmacy_fills') }}
    where is_maintenance
    group by 1, 2
),

scored as (
    select
        *,
        datediff('day', first_fill_date, date '2025-12-31') + 1 as days_in_period
    from per_class
)

select
    member_id,
    therapeutic_class,
    first_fill_date,
    fills,
    days_supplied,
    days_in_period,
    round(least(days_supplied, days_in_period) * 1.0 / days_in_period, 4)    as pdc,
    least(days_supplied, days_in_period) * 1.0 / days_in_period >= 0.8       as is_adherent
from scored
where days_in_period >= 90          -- measure only members with at least 90 days of therapy history
