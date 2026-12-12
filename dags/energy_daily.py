from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag, task

DBT = "/opt/airflow/dbt_venv/bin/dbt"
DBT_ARGS = "--project-dir /opt/airflow/dbt --profiles-dir /opt/airflow/dbt"


@dag(
    schedule="0 6 * * *",  # every day 06:00 UTC
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["energy", "daily"],
)
def energy_daily():
    @task
    def extract_energy(logical_date=None) -> list[str]:
        from energy_lakehouse.ingest import ingest_energy

        day = (logical_date - timedelta(days=1)).strftime("%Y-%m-%d")
        return ingest_energy(day, day)

    @task
    def extract_weather(logical_date=None) -> list[str]:
        from energy_lakehouse.ingest import ingest_weather

        end = logical_date - timedelta(days=1)
        start = end - timedelta(days=6)  # archive lags a few days, so reload a week
        return ingest_weather(start.strftime("%Y-%m-%d"), end.strftime("%Y-%m-%d"))

    dbt_build = BashOperator(
        task_id="dbt_build",
        bash_command=f"{DBT} deps {DBT_ARGS} && {DBT} build {DBT_ARGS}",
    )

    [extract_energy(), extract_weather()] >> dbt_build


energy_daily()
