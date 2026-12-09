with power as (
    select
        date_trunc('hour', p.ts_utc) as hour_utc,
        avg(case when m.category = 'load' then p.mw end) as load_mw,
        sum(case when m.category = 'renewable' then p.mw end) / 4 as renewable_mwh,
        sum(case when m.category in ('renewable', 'fossil', 'other') then p.mw end) / 4 as generation_mwh,
        avg(case when m.series_name = 'Solar' then p.mw end) as solar_mw,
        avg(case when m.series_name like 'Wind%' then p.mw end) * 2 as wind_mw
    from {{ ref('silver_power') }} p
    join {{ ref('series_map') }} m using (series_id)
    group by 1
),
price as (
    select date_trunc('hour', ts_utc) as hour_utc, avg(price_eur_mwh) as price_eur_mwh
    from {{ ref('silver_price') }} group by 1
),
weather as (
    select ts_utc as hour_utc,
           avg(temperature_c) as avg_temperature_c,
           avg(wind_speed_100m_kmh) as avg_wind_speed_100m_kmh,
           avg(shortwave_radiation_wm2) as avg_radiation_wm2
    from {{ ref('silver_weather') }} group by 1
)
select
    power.hour_utc,
    timezone('Europe/Berlin', power.hour_utc::timestamptz) as hour_berlin,
    power.* exclude (hour_utc),
    renewable_mwh / nullif(generation_mwh, 0) as renewable_share,
    price.price_eur_mwh,
    weather.* exclude (hour_utc)
from power
left join price using (hour_utc)
left join weather using (hour_utc)