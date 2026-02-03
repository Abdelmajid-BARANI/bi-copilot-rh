-- KPI: Monthly Recruitment Trends
-- Tendances mensuelles du recrutement

{{ config(
    materialized='view',
    tags=['kpis']
) }}

/*
    KPI: Tendances Mensuelles
    
    Définition: Évolution mensuelle des candidatures et recrutements
    Formule: COUNT GROUP BY year_month
    Usage: Identifier les patterns temporels
*/

with candidatures as (
    select * from {{ ref('fact_candidatures') }}
),

monthly_stats as (
    select
        application_year,
        application_month,
        application_year_month,
        
        count(*) as total_applications,
        sum(is_accepted) as accepted,
        sum(is_rejected) as rejected,
        sum(is_pending) as pending,
        
        count(distinct candidate_id) as unique_candidates,
        count(distinct job_offer_id) as active_offers,
        
        round(avg(cv_score)::numeric, 2) as avg_cv_score,
        round(100.0 * sum(is_accepted) / nullif(count(*), 0), 2) as acceptance_rate
        
    from candidatures
    group by application_year, application_month, application_year_month
)

select 
    *,
    -- Month over month change
    lag(total_applications) over (order by application_year_month) as prev_month_applications,
    total_applications - lag(total_applications) over (order by application_year_month) as mom_change
from monthly_stats
order by application_year_month
