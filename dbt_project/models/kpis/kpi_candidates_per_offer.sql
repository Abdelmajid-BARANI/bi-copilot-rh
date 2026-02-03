-- KPI: Candidates per Offer
-- Nombre de candidats par offre d'emploi

{{ config(
    materialized='view',
    tags=['kpis']
) }}

/*
    KPI: Candidatures par Offre
    
    Définition: Nombre total de candidatures reçues pour chaque offre d'emploi
    Formule: COUNT(candidature_id) GROUP BY job_offer_id
    Usage: Mesurer l'attractivité des offres
*/

with candidatures as (
    select * from {{ ref('fact_candidatures') }}
),

aggregated as (
    select
        job_offer_id,
        job_title,
        domain,
        job_location,
        
        count(*) as total_candidates,
        sum(is_accepted) as accepted,
        sum(is_rejected) as rejected,
        sum(is_pending) as pending,
        round(avg(cv_score)::numeric, 2) as avg_cv_score,
        
        -- Rates
        round(100.0 * sum(is_accepted) / nullif(count(*), 0), 2) as acceptance_rate,
        round(100.0 * sum(is_rejected) / nullif(count(*), 0), 2) as rejection_rate
        
    from candidatures
    group by job_offer_id, job_title, domain, job_location
)

select * from aggregated
order by total_candidates desc
