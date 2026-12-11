with mine as (
    select date_trunc('month', day) as month, 100 * avg(renewable_share) as share_pct
    from {{ ref('gold_daily_summary') }} group by 1
),
api as (
    select date_trunc('month', ts_utc) as month, avg(mw) as share_pct
    from {{ ref('silver_power') }}
    where series_id = 'renewable_share_of_generation' group by 1
)
select mine.month, mine.share_pct, api.share_pct as api_share_pct
from mine join api using (month)
where abs(mine.share_pct - api.share_pct) > 3