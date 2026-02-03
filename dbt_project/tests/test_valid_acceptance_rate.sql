-- Test: Acceptance rate between 0 and 100
-- Test de validité des taux

select domain, acceptance_rate
from {{ ref('kpi_acceptance_rejection_rate') }}
where acceptance_rate < 0 or acceptance_rate > 100
