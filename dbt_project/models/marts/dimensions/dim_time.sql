-- Dimension: Time (Mart)
-- Final time dimension for date analysis

{{ config(
    materialized='table',
    tags=['marts', 'dimensions']
) }}

with staged as (
    select * from {{ ref('stg_time') }}
)

select
    date_key,
    full_date,
    year,
    quarter,
    quarter_label,
    month,
    month_name,
    year_month,
    year_quarter,
    week,
    day_of_week,
    day_name,
    is_weekend,
    fiscal_year,
    fiscal_half,
    
    -- Additional time intelligence
    case when month in (1, 2, 3) then 'Q1'
         when month in (4, 5, 6) then 'Q2'
         when month in (7, 8, 9) then 'Q3'
         else 'Q4'
    end as quarter_name,
    
    case when day_of_week in (0, 6) then 'Weekend' else 'Weekday' end as day_type

from staged
