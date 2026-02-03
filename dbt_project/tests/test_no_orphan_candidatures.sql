-- Test: No orphan candidatures (all must have valid candidate)
-- Test d'intégrité référentielle

select c.candidature_id
from {{ ref('fact_candidatures') }} c
left join {{ ref('dim_candidates') }} d on c.candidate_id = d.candidate_id
where d.candidate_id is null
