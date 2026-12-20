-- Plan paid + member copay must equal ingredient cost + dispensing fee (or plan paid is 0 when copay covers it all).
select *
from {{ ref('fct_pharmacy_fills') }}
where plan_paid > 0
  and abs((plan_paid + member_copay) - gross_cost) > 0.01
