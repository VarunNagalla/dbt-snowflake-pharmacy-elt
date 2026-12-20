-- A fill dated before the member's coverage started points to a bad member match.
select f.fill_id
from {{ ref('fct_pharmacy_fills') }} f
join {{ ref('dim_member') }} m on m.member_id = f.member_id
where f.fill_date < m.effective_date
