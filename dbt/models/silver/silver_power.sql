with raw as (
    select
        regexp_extract(filename, '_(\d{8}T\d{6}Z)\.json$', 1) as loaded_at,
        unnest(data) as r
    from {{ source('bronze', 'public_power') }}
),
flat as (
    select loaded_at, r.timestamp::timestamptz as ts, unnest(r."values") from raw
),
long as (
    unpivot flat
    on columns(* exclude (loaded_at, ts))
    into name series_id value mw
)
select
    series_id,
    timezone('UTC', ts) as ts_utc,
    mw::double as mw,
    loaded_at
from long
qualify row_number() over (partition by series_id, ts order by loaded_at desc) = 1