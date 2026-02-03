-- Staging: HR Staff
-- Source: dim_hr table
-- Cleans and standardizes HR staff data

{{ config(
    materialized='view',
    tags=['staging', 'hr']
) }}

with source as (
    select * from {{ source('raw', 'dim_hr') }}
),

cleaned as (
    select
        hr_id,
        trim(name) as hr_name,
        lower(trim(email)) as email,
        trim(department) as department,
        trim(role) as role,
        is_active,
        
        -- Derived fields
        case 
            when lower(role) like '%senior%' then 'Senior'
            when lower(role) like '%manager%' then 'Manager'
            when lower(role) like '%coordinator%' then 'Coordinator'
            else 'Recruiter'
        end as role_level
        
    from source
    where hr_id is not null
)

select * from cleaned
