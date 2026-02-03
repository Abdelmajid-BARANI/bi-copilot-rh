-- Test: CV scores within valid range (0-100)
-- Test de validité des scores

select candidature_id, cv_score
from {{ ref('fact_candidatures') }}
where cv_score < 0 or cv_score > 100
