{{ config(severity='warn') }}  -- warn, not error: on a laptop that is off for a few days the data is legitimately old
select max(day) as newest_day
from {{ ref('gold_daily_summary') }}
having max(day) < current_date - interval 2 day