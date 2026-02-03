-- Fact: Interviews
-- Final interview fact with all dimensions joined

{{ config(
    materialized='table',
    tags=['marts', 'facts']
) }}

with interviews as (
    select * from {{ ref('stg_interviews') }}
),

candidatures as (
    select * from {{ ref('stg_candidatures') }}
),

hr_staff as (
    select * from {{ ref('stg_hr_staff') }}
),

time_dim as (
    select * from {{ ref('stg_time') }}
),

job_offers as (
    select * from {{ ref('stg_job_offers') }}
),

final as (
    select
        -- Keys
        i.interview_id,
        i.candidature_id,
        i.hr_id,
        i.interview_date_id,
        
        -- Interview attributes
        i.interview_type,
        i.interview_type_normalized,
        i.duration_minutes,
        i.interview_score,
        i.feedback,
        i.result,
        i.is_passed,
        i.is_failed,
        
        -- Candidature context
        c.candidate_id,
        c.job_offer_id,
        c.status as candidature_status,
        c.cv_score,
        
        -- HR context
        hr.hr_name,
        hr.department as hr_department,
        hr.role_level as hr_role_level,
        
        -- Job context
        jo.job_title,
        jo.domain,
        
        -- Time context
        t.full_date as interview_date,
        t.year as interview_year,
        t.month as interview_month,
        t.quarter as interview_quarter,
        t.year_month as interview_year_month,
        t.day_name as interview_day
        
    from interviews i
    left join candidatures c on i.candidature_id = c.candidature_id
    left join hr_staff hr on i.hr_id = hr.hr_id
    left join time_dim t on i.interview_date_id = t.date_key
    left join job_offers jo on c.job_offer_id = jo.job_offer_id
)

select * from final
