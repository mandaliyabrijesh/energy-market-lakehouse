with raw as (
    select
        city,
        regexp_extract(filename, '_(\d{8}T\d{6}Z)\.json$', 1) as loaded_at,
        unnest(hourly.time)::timestamp as ts_utc,
        unnest(hourly.temperature_2m) as temperature_c,
        unnest(hourly.wind_speed_100m) as wind_speed_100m_kmh,
        unnest(hourly.shortwave_radiation) as shortwave_radiation_wm2,
        unnest(hourly.cloud_cover) as cloud_cover_pct
    from {{ source('bronze', 'hourly_weather') }}
)
select * exclude (loaded_at)
from raw
qualify row_number() over (partition by city, ts_utc order by loaded_at desc) = 1