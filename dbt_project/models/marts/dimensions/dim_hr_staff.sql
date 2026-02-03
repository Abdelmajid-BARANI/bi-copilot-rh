-- Dimension: HR Staff (Mart)
-- Final HR staff dimension with interview metrics

{{ config(
    materialized='table',
    tags=['marts', 'dimensions']
) }}

with staged as (
    select * from {{ ref('stg_hr_staff') }}
),

interview_stats as (
    select 
        hr_id,
        count(*) as total_interviews,
        sum(is_passed) as passed_count,
        sum(is_failed) as failed_count,
        avg(interview_score) as avg_interview_score,
        avg(duration_minutes) as avg_duration_minutes
    from {{ ref('stg_interviews') }}
    group by hr_id
),

final as (
    select
        s.hr_id,
        s.hr_name,
        s.email,
        s.department,
        s.role,
        s.role_level,
        s.is_active,
        
        -- Aggregated stats
        coalesce(ist.total_interviews, 0) as total_interviews,
        coalesce(ist.passed_count, 0) as passed_interviews,
        coalesce(ist.failed_count, 0) as failed_interviews,
        round(coalesce(ist.avg_interview_score, 0)::numeric, 2) as avg_interview_score,
        round(coalesce(ist.avg_duration_minutes, 0)::numeric, 0) as avg_duration_minutes,
        
        -- Computed metrics
        case 
            when coalesce(ist.total_interviews, 0) > 0 
            then round((ist.passed_count::numeric / ist.total_interviews) * 100, 2)
            else 0 
        end as pass_rate
        
    from staged s
    left join interview_stats ist on s.hr_id = ist.hr_id
)

select * from final
