-- Monthly plan spend by therapeutic class, generic dispensing rate and per-member-per-month (PMPM) cost.
with monthly as (
    select
        fill_month,
        therapeutic_class,
        count(*)                                              as fills,
        sum(case when is_generic then 1 else 0 end)           as generic_fills,
        sum(gross_cost)                                       as gross_cost,
        sum(plan_paid)                                        as plan_paid,
        sum(member_copay)                                     as member_copay
    from {{ ref('fct_pharmacy_fills') }}
    group by 1, 2
),

members as (select count(*) as member_count from {{ ref('dim_member') }})

select
    monthly.*,
    round(generic_fills * 1.0 / fills, 4)                                          as generic_dispensing_rate,
    round(plan_paid / members.member_count, 2)                                     as plan_paid_pmpm,
    round(plan_paid / sum(plan_paid) over (partition by fill_month), 4)            as share_of_month_spend
from monthly
cross join members
