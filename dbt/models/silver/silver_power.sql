{{ config(materialized='incremental', unique_key=['series_id', 'ts_utc'], incremental_strategy='delete+insert') }}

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
select series_id, timezone('UTC', ts) as ts_utc, mw::double as mw, loaded_at
from long
{% if is_incremental() %}
where loaded_at > (select max(loaded_at) from {{ this }})
{% endif %}
qualify row_number() over (partition by series_id, ts order by loaded_at desc) = 1