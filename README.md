# Energy Market Lakehouse

![CI](https://github.com/mandaliyabrijesh/energy-market-lakehouse/actions/workflows/ci.yml/badge.svg)

A daily batch pipeline that loads two years of German electricity generation, load, day-ahead prices and weather
(about 1.5 million power rows across 21 series) into a Bronze → Silver → Gold lakehouse, orchestrated by Airflow,
modelled and tested with dbt, and checked by 14 data tests and CI on every push.

![Architecture](docs/architecture.png)

## Highlights

- **End-to-end and reproducible:** one `docker compose up` starts Airflow, S3-compatible storage and the warehouse.
- **Validated numbers:** the computed renewable share matches the source's published figure within ±2 percentage
  points in every one of 25 months.
- **Quality gate:** a failing data test stops the run before Gold. Demonstrated by tightening the price range:
  41,979 rows failed and all 7 downstream nodes were skipped.
- **Handles real-world data changes:** day-ahead prices switched from hourly to 15-minute resolution in autumn
  2025; Silver keeps both, Gold aggregates per hour.
- **Incremental models:** Silver only reads new Bronze files (0.87 s vs 1.49 s for a full rebuild on today's
  data; the gap grows as Bronze grows).

## Tech stack

| Layer | Tool |
| --- | --- |
| Orchestration | Apache Airflow 3 (LocalExecutor, Docker Compose) |
| Object storage (Bronze) | SeaweedFS, S3 API |
| Warehouse (Silver, Gold) | DuckDB |
| Transformation and tests | dbt-core, dbt-duckdb, dbt_utils |
| Extraction | Python (requests, tenacity, boto3) |
| Quality and CI | dbt tests, pytest, ruff, GitHub Actions |
| Python tooling | uv |

## Data sources

| Source | Data | Resolution |
| --- | --- | --- |
| [Energy-Charts API](https://api.energy-charts.info/) (Fraunhofer ISE) | Public net generation by source, load, renewable shares | 15 minutes |
| Energy-Charts API, data from Bundesnetzagentur / SMARD.de | Day-ahead price, bidding zone DE-LU | hourly, 15 minutes from autumn 2025 |
| [Open-Meteo Historical Weather API](https://open-meteo.com/) | Temperature, wind speed at 100 m, solar radiation, cloud cover for 10 German cities | hourly |

Data is used under CC BY 4.0 with attribution (Energy-Charts.info; Bundesnetzagentur | SMARD.de) and Open-Meteo's
terms for non-commercial use. No raw data is stored in this repository.

## How it works

1. **Extract (Airflow, Python).** `energy_daily` runs every day at 06:00 UTC and loads yesterday's power and price
   data plus the last 7 days of weather (the weather archive lags a few days). `energy_backfill` loads history
   month by month. Requests respect the API's limit of about 2 per minute and retry on HTTP 429.
2. **Bronze (SeaweedFS).** Every API response is stored unchanged as JSON, one file per call, with the load time in
   the file name. Bronze is append-only, so nothing is ever overwritten.
3. **Silver (dbt, DuckDB).** dbt reads Bronze straight from S3, unpacks the nested JSON, converts timestamps to UTC
   and keeps only the newest copy of each data point. Incremental models process only new files.
4. **Gold (dbt, DuckDB).** `gold_hourly_market` joins power, price and weather per hour; `gold_daily_summary` gives
   daily load, renewable share, price statistics, negative-price hours and the wind-price correlation.
5. **Tests.** `dbt build` runs models and tests together; a failed test fails the Airflow task.

![dbt lineage](docs/lineage.png)

## Data model

| Layer | Table | Grain | Rows (Dec 2026) |
| --- | --- | --- | --- |
| Silver | `silver_power` | one series × 15 minutes | ~1.5 M (21 series) |
| Silver | `silver_price` | 15 minutes (hourly before autumn 2025) | ~48 k |
| Silver | `silver_weather` | one city × hour | ~177 k (10 cities) |
| Seed | `series_map` | one power series | 21 |
| Gold | `gold_hourly_market` | one hour | ~17.7 k |
| Gold | `gold_daily_summary` | one German calendar day | ~740 |

`series_map` classifies each series as renewable, fossil, other generation, load or excluded. Excluded are
series that are not generation (pumped-storage consumption and cross-border trading can be negative, residual load
is derived) and the two share series, which are in % rather than MW. Waste is partly biogenic but is kept out of
renewables to stay conservative.

## Data quality

14 data tests run on every build, for example:

- uniqueness of `(series_id, ts_utc)` in Silver and one row per day in Gold
- every power series exists in `series_map` (warning, so a new series from the API does not stop the pipeline)
- price within plausible day-ahead bounds (−500 to 4,000 €/MWh)
- every full day has 96 quarter-hours (92 or 100 on daylight-saving days)
- Gold is no older than 2 days (warning: on a laptop that is off, old data is expected)
- monthly renewable share within 3 points of the source's own figure

![Quality gate in Airflow](docs/quality_gate_airflow.png)

## Results

| Metric | Value |
| --- | --- |
| History loaded | Dec 2024 – Dec 2026 |
| Backfill (24 months) | about 31 minutes, limited by the API rate limit |
| Daily run | about 1.5 minutes end to end |
| dbt build | 20 nodes (5 models, 1 seed, 14 tests) in under 2 seconds |
| Renewable share vs source | within ±2 pp in all 25 months |

**What the data shows:** the renewable share follows a clear seasonal pattern, peaking at 74% in June 2025 when
solar output is highest and dropping to around 44–50% in late autumn and winter.

## Run it yourself

Requirements: Docker Desktop with at least 6 GB of memory, git, and optionally [uv](https://docs.astral.sh/uv/)
for tests.

```bash
git clone https://github.com/mandaliyabrijesh/energy-market-lakehouse.git
cd energy-market-lakehouse
cp .env.example .env                                   # set AIRFLOW_UID to the output of `id -u`
cp seaweedfs/s3.example.json seaweedfs/s3.json
docker compose build
docker compose up airflow-init
docker compose up -d
```

1. Open Airflow at http://localhost:8080 (login `airflow` / `airflow`).
2. Trigger `energy_backfill` (about 30 minutes for 24 months) and switch on `energy_daily`.
3. Build the warehouse:

```bash
make dbt cmd=deps
make dbt cmd=seed
make dbt cmd=build
```

4. Query Gold read-only:

```bash
duckdb -readonly data/warehouse.duckdb -c "SELECT * FROM main_gold.gold_daily_summary ORDER BY day DESC LIMIT 7"
```

Bronze files can be browsed at http://localhost:8888/buckets/bronze/.

Tests and linting on your machine:

```bash
uv sync
uv run ruff check .
uv run pytest -q
```

## Project structure

```text
energy-market-lakehouse/
├── dags/                  # energy_daily and energy_backfill DAGs
├── src/energy_lakehouse/  # API clients, Bronze writer, ingest functions
├── dbt/
│   ├── models/silver/     # incremental Silver models
│   ├── models/gold/       # Gold tables
│   ├── seeds/             # series_map.csv
│   └── tests/             # singular data tests
├── tests/                 # pytest unit tests (API mocked)
├── docs/                  # diagrams and screenshots
├── docker-compose.yaml
├── Dockerfile             # Airflow image + dbt in its own virtual env
└── Makefile               # `make dbt cmd=...` shortcut
```

## Design decisions

- **Append-only Bronze, deduplication in Silver:** reruns never lose or double data (idempotent pipeline).
- **Monthly backfill separate from the daily DAG:** day-by-day history would take about 12 hours at 2 requests per
  minute; month by month takes about 30 minutes.
- **UTC in Silver, Berlin time in Gold:** avoids daylight-saving errors in joins; business tables use local days.
- **DuckDB as warehouse:** fast and free, but single-writer, so dbt runs must not overlap. A shared setup would use
  a server warehouse such as Postgres, Snowflake or Databricks.
- **Retries for transient errors only:** retries help with network issues or locks, not with failed data tests;
  a production setup would fail data-test tasks fast.
- **SeaweedFS instead of MinIO:** MinIO's community edition stopped shipping images in 2025 and was archived in
  2026, so a maintained S3-compatible store was chosen.

## Next steps

- Store Silver and Gold as Apache Iceberg tables
- Superset dashboard on the Gold tables
- Electricity load forecasting with MLflow on `gold_hourly_market`
- Databricks version with Auto Loader and a Lakeflow declarative pipeline

## Author

Brijesh Mandaliya · [brijeshmandaliya.com](https://brijeshmandaliya.com/)