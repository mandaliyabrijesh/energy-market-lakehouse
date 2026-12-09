select
    cast(hour_berlin as date) as day,
    sum(load_mw) as load_mwh,
    sum(renewable_mwh) / nullif(sum(generation_mwh), 0) as renewable_share,
    avg(price_eur_mwh) as avg_price_eur_mwh,
    min(price_eur_mwh) as min_price_eur_mwh,
    max(price_eur_mwh) as max_price_eur_mwh,
    count(*) filter (where price_eur_mwh < 0) as negative_price_hours,
    corr(wind_mw, price_eur_mwh) as wind_price_correlation
from {{ ref('gold_hourly_market') }}
group by 1