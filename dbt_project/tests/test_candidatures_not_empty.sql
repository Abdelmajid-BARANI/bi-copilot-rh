-- Test: Total candidatures should be positive
-- Test d'intégrité des candidatures

select count(*) as total
from {{ ref('fact_candidatures') }}
having count(*) = 0
