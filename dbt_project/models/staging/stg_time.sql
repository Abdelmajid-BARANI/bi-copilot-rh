-- Staging: Time Dimension
-- Source: dim_time table
-- Calendar dimension for date analysis

{{ config(
    materialized='view',
    tags=['staging', 'time']
) }}

with source as (
    select * from {{ source('raw', 'dim_time') }}
),

cleaned as (
    select
        date_key,
        full_date,
        year,
        quarter,
        month,
        trim(month_name) as month_name,
        week,
        day_of_week,
        trim(day_name) as day_name,
        is_weekend,
        
        -- Derived fields
        concat('Q', quarter) as quarter_label,
        concat(year, '-', lpad(month::text, 2, '0')) as year_month,
        concat(year, '-Q', quarter) as year_quarter,
        
        -- Fiscal periods (assuming fiscal year = calendar year)
        year as fiscal_year,
        case 
            when month <= 6 then 1 
            else 2 
        end as fiscal_half
        
    from source
    where date_key is not null
)

select * from cleaned
