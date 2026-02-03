-- KPI: Top Skills Demanded
-- Compétences les plus recherchées

{{ config(
    materialized='view',
    tags=['kpis']
) }}

/*
    KPI: Top Compétences Demandées
    
    Définition: Compétences les plus fréquentes parmi les candidatures acceptées
    Formule: COUNT par skill unnested
    Usage: Identifier les compétences clés du marché
*/

with candidates as (
    select * from {{ ref('stg_candidates') }}
    where skills is not null
),

candidatures as (
    select * from {{ ref('fact_candidatures') }}
),

-- Unnest skills from candidates
skills_unnested as (
    select 
        c.candidate_id,
        c.experience_level,
        trim(unnest(c.skills_array)) as skill,
        cand.domain,
        cand.status
    from candidates c
    join candidatures cand on c.candidate_id = cand.candidate_id
),

aggregated as (
    select
        domain,
        skill,
        
        count(*) as demand_count,
        sum(case when status = 'accepted' then 1 else 0 end) as accepted_with_skill,
        round(100.0 * sum(case when status = 'accepted' then 1 else 0 end) / nullif(count(*), 0), 2) as skill_acceptance_rate
        
    from skills_unnested
    where skill is not null and skill != ''
    group by domain, skill
)

select 
    *,
    row_number() over (partition by domain order by demand_count desc) as rank_in_domain
from aggregated
order by demand_count desc
