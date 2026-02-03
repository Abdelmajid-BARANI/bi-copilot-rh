-- Dimension: Candidates (Mart)
-- Final candidate dimension with all enrichments

{{ config(
    materialized='table',
    tags=['marts', 'dimensions']
) }}

with staged as (
    select * from {{ ref('stg_candidates') }}
),

candidature_stats as (
    select 
        candidate_id,
        count(*) as total_applications,
        sum(is_accepted) as accepted_count,
        sum(is_rejected) as rejected_count,
        avg(cv_score) as avg_cv_score
    from {{ ref('stg_candidatures') }}
    group by candidate_id
),

final as (
    select
        s.candidate_id,
        s.candidate_name,
        s.email,
        s.phone,
        s.location,
        s.experience_years,
        s.experience_level,
        s.education_level,
        s.skills,
        s.skills_array,
        s.created_at,
        
        -- Aggregated stats
        coalesce(cs.total_applications, 0) as total_applications,
        coalesce(cs.accepted_count, 0) as accepted_applications,
        coalesce(cs.rejected_count, 0) as rejected_applications,
        round(coalesce(cs.avg_cv_score, 0)::numeric, 2) as avg_cv_score,
        
        -- Computed metrics
        case 
            when coalesce(cs.total_applications, 0) > 0 
            then round((cs.accepted_count::numeric / cs.total_applications) * 100, 2)
            else 0 
        end as acceptance_rate
        
    from staged s
    left join candidature_stats cs on s.candidate_id = cs.candidate_id
)

select * from final
