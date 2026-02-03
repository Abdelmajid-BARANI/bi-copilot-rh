-- Staging: Interviews
-- Source: fact_interview table
-- Cleans and standardizes interview data

{{ config(
    materialized='view',
    tags=['staging', 'interviews']
) }}

with source as (
    select * from {{ source('raw', 'fact_interview') }}
),

cleaned as (
    select
        interview_id,
        candidature_id,
        hr_id,
        interview_date_id,
        trim(interview_type) as interview_type,
        coalesce(duration_minutes, 0) as duration_minutes,
        coalesce(score, 0) as interview_score,
        feedback,
        lower(trim(result)) as result,
        
        -- Result flags
        case when lower(result) = 'pass' then 1 else 0 end as is_passed,
        case when lower(result) = 'fail' then 1 else 0 end as is_failed,
        
        -- Interview type normalized
        case 
            when lower(interview_type) like '%phone%' then 'Phone Screen'
            when lower(interview_type) like '%technical%' then 'Technical'
            when lower(interview_type) like '%hr%' then 'HR'
            when lower(interview_type) like '%final%' then 'Final'
            else interview_type
        end as interview_type_normalized
        
    from source
    where interview_id is not null
)

select * from cleaned
