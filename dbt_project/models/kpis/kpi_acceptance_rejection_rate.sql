-- KPI: Acceptance & Rejection Rates by Domain
-- Taux d'acceptation et de rejet par domaine

{{ config(
    materialized='view',
    tags=['kpis']
) }}

/*
    KPI: Taux d'Acceptation/Rejet
    
    Définition: Pourcentage de candidatures acceptées ou rejetées par domaine
    Formule: (Acceptées ou Rejetées / Total) × 100
    Usage: Évaluer la sélectivité par domaine
*/

with candidatures as (
    select * from {{ ref('fact_candidatures') }}
),

aggregated as (
    select
        domain,
        
        count(*) as total_applications,
        sum(is_accepted) as accepted,
        sum(is_rejected) as rejected,
        sum(is_pending) as pending,
        
        -- Rates
        round(100.0 * sum(is_accepted) / nullif(count(*), 0), 2) as acceptance_rate,
        round(100.0 * sum(is_rejected) / nullif(count(*), 0), 2) as rejection_rate,
        round(100.0 * sum(is_pending) / nullif(count(*), 0), 2) as pending_rate,
        
        -- Additional metrics
        round(avg(cv_score)::numeric, 2) as avg_cv_score,
        count(distinct job_offer_id) as unique_offers,
        count(distinct candidate_id) as unique_candidates
        
    from candidatures
    group by domain
)

select * from aggregated
order by total_applications desc
