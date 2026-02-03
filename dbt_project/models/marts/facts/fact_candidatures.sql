-- Fact: Candidatures (Applications)
-- Final candidature fact with all dimensions joined

{{ config(
    materialized='table',
    tags=['marts', 'facts']
) }}

with candidatures as (
    select * from {{ ref('stg_candidatures') }}
),

candidates as (
    select * from {{ ref('stg_candidates') }}
),

job_offers as (
    select * from {{ ref('stg_job_offers') }}
),

time_dim as (
    select * from {{ ref('stg_time') }}
),

final as (
    select
        -- Keys
        c.candidature_id,
        c.candidate_id,
        c.job_offer_id,
        c.application_date_id,
        c.decision_date_id,
        
        -- Candidature attributes
        c.status,
        c.cv_score,
        c.cv_score_bucket,
        c.application_source,
        c.is_accepted,
        c.is_rejected,
        c.is_pending,
        
        -- Candidate context
        cand.candidate_name,
        cand.experience_years,
        cand.experience_level,
        cand.location as candidate_location,
        
        -- Job offer context
        jo.job_title,
        jo.domain,
        jo.department,
        jo.location as job_location,
        jo.salary_midpoint,
        jo.salary_bracket,
        
        -- Time context (application)
        t_app.full_date as application_date,
        t_app.year as application_year,
        t_app.month as application_month,
        t_app.quarter as application_quarter,
        t_app.year_month as application_year_month,
        
        -- Time context (decision)
        t_dec.full_date as decision_date,
        
        -- Computed: Lead time
        case 
            when t_dec.full_date is not null 
            then (t_dec.full_date - t_app.full_date)
            else null 
        end as lead_time_days
        
    from candidatures c
    left join candidates cand on c.candidate_id = cand.candidate_id
    left join job_offers jo on c.job_offer_id = jo.job_offer_id
    left join time_dim t_app on c.application_date_id = t_app.date_key
    left join time_dim t_dec on c.decision_date_id = t_dec.date_key
)

select * from final
