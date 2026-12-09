import calendar
from datetime import datetime

from airflow.sdk import dag, task


@dag(
    schedule=None,                     # only runs when you trigger it
    start_date=datetime(2026, 1, 1),
    catchup=False,
    params={"start_month": "2024-12", "end_month": "2026-11"},
    tags=["energy", "backfill"],
)
def energy_backfill():
    @task
    def month_windows(params=None) -> list[list[str]]:
        y, m = map(int, params["start_month"].split("-"))
        end_y, end_m = map(int, params["end_month"].split("-"))
        windows = []
        while (y, m) <= (end_y, end_m):
            last = calendar.monthrange(y, m)[1]
            windows.append([f"{y}-{m:02d}-01", f"{y}-{m:02d}-{last}"])
            y, m = (y + 1, 1) if m == 12 else (y, m + 1)
        return windows

    @task(max_active_tis_per_dag=1)    # one month at a time = respects the rate limit
    def load_month(window: list[str]) -> None:
        import time
        from energy_lakehouse.ingest import ingest_energy, ingest_weather
        start, end = window
        ingest_energy(start, end)
        ingest_weather(start, end)
        time.sleep(35)

    load_month.expand(window=month_windows())


energy_backfill()