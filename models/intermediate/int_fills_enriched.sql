-- Fills joined to drug reference, with cost totals and month for reporting.
select
    f.fill_id,
    f.member_id,
    f.pharmacy_id,
    f.ndc_code,
    d.drug_name,
    d.therapeutic_class,
    d.is_generic,
    d.is_maintenance,
    f.fill_date,
    date_trunc('month', f.fill_date)                    as fill_month,
    f.days_supply,
    f.quantity,
    f.ingredient_cost,
    f.dispensing_fee,
    f.ingredient_cost + f.dispensing_fee                as gross_cost,
    f.member_copay,
    f.plan_paid
from {{ ref('stg_fills') }} f
join {{ ref('drug_reference') }} d on d.ndc_code = f.ndc_code
