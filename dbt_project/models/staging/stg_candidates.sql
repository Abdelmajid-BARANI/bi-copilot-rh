-- Staging: Candidates
-- Source: dim_candidate table
-- Cleans and standardizes candidate data

{{ config(
    materialized='view',
    tags=['staging', 'candidates']
) }}

with source as (
    select * from {{ source('raw', 'dim_candidate') }}
),

cleaned as (
    select
        candidate_id,
        name as candidate_name,
        lower(trim(email)) as email,
        phone,
        trim(location) as location,
        coalesce(experience_years, 0) as experience_years,
        education_level,
        skills,
        created_at,
        
        -- Derived fields
        case 
            when experience_years < 2 then 'Junior'
            when experience_years < 5 then 'Mid-Level'
            when experience_years < 10 then 'Senior'
            else 'Expert'
        end as experience_level,
        
        -- Skills array
        string_to_array(skills, ',') as skills_array
        
    from source
    where candidate_id is not null
)

select * from cleaned
