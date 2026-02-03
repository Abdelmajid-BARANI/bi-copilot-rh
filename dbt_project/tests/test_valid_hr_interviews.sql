-- Test: All interviews have valid HR staff
-- Test d'intégrité des entretiens

select i.interview_id
from {{ ref('fact_interviews') }} i
left join {{ ref('dim_hr_staff') }} h on i.hr_id = h.hr_id
where h.hr_id is null
