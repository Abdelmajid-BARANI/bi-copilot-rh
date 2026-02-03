-- Staging: Candidatures (Applications)
-- Source: fact_candidature table
-- Cleans and standardizes application data

{{ config(
    materialized='view',
    tags=['staging', 'candidatures']
) }}

with source as (
    select * from {{ source('raw', 'fact_candidature') }}
),

cleaned as (
    select
        candidature_id,
        candidate_id,
        job_offer_id,
        application_date_id,
        decision_date_id,
        lower(trim(status)) as status,
        coalesce(cv_score, 0) as cv_score,
        trim(source) as application_source,
        notes,
        
        -- Status flags
        case when lower(status) = 'accepted' then 1 else 0 end as is_accepted,
        case when lower(status) = 'rejected' then 1 else 0 end as is_rejected,
        case when lower(status) = 'pending' then 1 else 0 end as is_pending,
        
        -- CV score bucket
        case 
            when cv_score >= 80 then 'Excellent'
            when cv_score >= 60 then 'Good'
            when cv_score >= 40 then 'Average'
            else 'Below Average'
        end as cv_score_bucket
        
    from source
    where candidature_id is not null
)

select * from cleaned
