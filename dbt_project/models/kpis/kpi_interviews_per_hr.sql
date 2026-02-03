-- KPI: Interviews per HR
-- Nombre d'entretiens par recruteur

{{ config(
    materialized='view',
    tags=['kpis']
) }}

/*
    KPI: Entretiens par RH
    
    Définition: Nombre d'entretiens conduits par chaque recruteur
    Formule: COUNT(interview_id) GROUP BY hr_id
    Usage: Mesurer la charge de travail et la performance des recruteurs
*/

with interviews as (
    select * from {{ ref('fact_interviews') }}
),

aggregated as (
    select
        hr_id,
        hr_name,
        hr_department,
        hr_role_level,
        
        count(*) as total_interviews,
        sum(is_passed) as passed_interviews,
        sum(is_failed) as failed_interviews,
        
        -- By type
        sum(case when interview_type_normalized = 'Phone Screen' then 1 else 0 end) as phone_screens,
        sum(case when interview_type_normalized = 'Technical' then 1 else 0 end) as technical_interviews,
        sum(case when interview_type_normalized = 'HR' then 1 else 0 end) as hr_interviews,
        sum(case when interview_type_normalized = 'Final' then 1 else 0 end) as final_interviews,
        
        -- Metrics
        round(avg(interview_score)::numeric, 2) as avg_score,
        round(avg(duration_minutes)::numeric, 0) as avg_duration_minutes,
        round(100.0 * sum(is_passed) / nullif(count(*), 0), 2) as pass_rate
        
    from interviews
    group by hr_id, hr_name, hr_department, hr_role_level
)

select * from aggregated
order by total_interviews desc
