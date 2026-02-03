-- Staging: Job Offers
-- Source: dim_job_offer table
-- Cleans and standardizes job offer data

{{ config(
    materialized='view',
    tags=['staging', 'job_offers']
) }}

with source as (
    select * from {{ source('raw', 'dim_job_offer') }}
),

cleaned as (
    select
        job_offer_id,
        trim(title) as job_title,
        trim(domain) as domain,
        trim(department) as department,
        trim(location) as location,
        contract_type,
        coalesce(salary_min, 0) as salary_min,
        coalesce(salary_max, 0) as salary_max,
        coalesce(required_experience, 0) as required_experience,
        is_active,
        created_at,
        
        -- Derived fields
        (coalesce(salary_min, 0) + coalesce(salary_max, 0)) / 2 as salary_midpoint,
        
        case 
            when salary_max > 70000 then 'High'
            when salary_max > 50000 then 'Medium'
            else 'Entry'
        end as salary_bracket
        
    from source
    where job_offer_id is not null
)

select * from cleaned
