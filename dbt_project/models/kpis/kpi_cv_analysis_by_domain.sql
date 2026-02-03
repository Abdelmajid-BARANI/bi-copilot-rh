-- KPI: CV Score Analysis by Domain
-- Analyse des scores CV par domaine

{{ config(
    materialized='view',
    tags=['kpis']
) }}

/*
    KPI: Analyse CV par Domaine
    
    Définition: Distribution des scores CV par domaine et statut
    Formule: AVG, MIN, MAX, percentiles de cv_score
    Usage: Évaluer la qualité des candidatures par domaine
*/

with candidatures as (
    select * from {{ ref('fact_candidatures') }}
),

aggregated as (
    select
        domain,
        status,
        
        count(*) as cv_count,
        round(avg(cv_score)::numeric, 2) as avg_score,
        min(cv_score) as min_score,
        max(cv_score) as max_score,
        round(stddev(cv_score)::numeric, 2) as std_score,
        
        -- Distribution
        sum(case when cv_score >= 80 then 1 else 0 end) as excellent_count,
        sum(case when cv_score >= 60 and cv_score < 80 then 1 else 0 end) as good_count,
        sum(case when cv_score >= 40 and cv_score < 60 then 1 else 0 end) as average_count,
        sum(case when cv_score < 40 then 1 else 0 end) as below_average_count
        
    from candidatures
    group by domain, status
)

select * from aggregated
order by domain, status
