-- Dimension: Job Offers (Mart)
-- Final job offer dimension with recruitment metrics

{{ config(
    materialized='table',
    tags=['marts', 'dimensions']
) }}

with staged as (
    select * from {{ ref('stg_job_offers') }}
),

candidature_stats as (
    select 
        job_offer_id,
        count(*) as total_candidates,
        sum(is_accepted) as accepted_count,
        sum(is_rejected) as rejected_count,
        sum(is_pending) as pending_count,
        avg(cv_score) as avg_cv_score
    from {{ ref('stg_candidatures') }}
    group by job_offer_id
),

final as (
    select
        s.job_offer_id,
        s.job_title,
        s.domain,
        s.department,
        s.location,
        s.contract_type,
        s.salary_min,
        s.salary_max,
        s.salary_midpoint,
        s.salary_bracket,
        s.required_experience,
        s.is_active,
        s.created_at,
        
        -- Aggregated stats
        coalesce(cs.total_candidates, 0) as total_candidates,
        coalesce(cs.accepted_count, 0) as accepted_candidates,
        coalesce(cs.rejected_count, 0) as rejected_candidates,
        coalesce(cs.pending_count, 0) as pending_candidates,
        round(coalesce(cs.avg_cv_score, 0)::numeric, 2) as avg_cv_score,
        
        -- Computed metrics
        case 
            when coalesce(cs.total_candidates, 0) > 0 
            then round((cs.accepted_count::numeric / cs.total_candidates) * 100, 2)
            else 0 
        end as acceptance_rate,
        
        case 
            when coalesce(cs.total_candidates, 0) > 0 
            then round((cs.rejected_count::numeric / cs.total_candidates) * 100, 2)
            else 0 
        end as rejection_rate
        
    from staged s
    left join candidature_stats cs on s.job_offer_id = cs.job_offer_id
)

select * from final
