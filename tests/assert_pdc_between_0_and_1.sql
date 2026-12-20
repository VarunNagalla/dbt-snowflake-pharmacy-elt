select * from {{ ref('mart_member_adherence') }} where pdc < 0 or pdc > 1
