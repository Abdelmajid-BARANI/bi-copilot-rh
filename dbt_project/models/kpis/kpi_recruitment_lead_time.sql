-- KPI: Recruitment Lead Time
-- Délai moyen de recrutement

{{ config(
    materialized='view',
    tags=['kpis']
) }}

/*
    KPI: Délai de Recrutement (Lead Time)
    
    Définition: Temps moyen entre la candidature et la décision
    Formule: AVG(decision_date - application_date)
    Usage: Mesurer l'efficacité du processus de recrutement
*/

with candidatures as (
    select * from {{ ref('fact_candidatures') }}
    where status in ('accepted', 'rejected')
      and lead_time_days is not null
),

by_domain as (
    select
        domain,
        status,
        
        count(*) as total_decisions,
        round(avg(lead_time_days)::numeric, 1) as avg_lead_time_days,
        min(lead_time_days) as min_lead_time_days,
        max(lead_time_days) as max_lead_time_days,
        percentile_cont(0.5) within group (order by lead_time_days) as median_lead_time_days
        
    from candidatures
    group by domain, status
),

by_job as (
    select
        job_offer_id,
        job_title,
        domain,
        
        count(*) as total_decisions,
        round(avg(lead_time_days)::numeric, 1) as avg_lead_time_days,
        sum(case when lead_time_days <= 14 then 1 else 0 end) as within_2_weeks,
        sum(case when lead_time_days <= 30 then 1 else 0 end) as within_1_month
        
    from candidatures
    group by job_offer_id, job_title, domain
)

-- Return by domain (default view)
select * from by_domain
order by domain, status
