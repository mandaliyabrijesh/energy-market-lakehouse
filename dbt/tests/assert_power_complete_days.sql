select cast(timezone('Europe/Berlin', ts_utc::timestamptz) as date) as day,
       count(distinct ts_utc) as quarter_hours
from {{ ref('silver_power') }}
where series_id = 'load'
group by 1
having count(distinct ts_utc) not in (92, 96, 100)
   and day < current_date