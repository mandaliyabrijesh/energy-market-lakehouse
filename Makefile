.PHONY: dbt

DBT = docker compose exec airflow-scheduler /opt/airflow/dbt_venv/bin/dbt
DBT_ARGS = --project-dir /opt/airflow/dbt --profiles-dir /opt/airflow/dbt

dbt:
	$(DBT) $(cmd) $(DBT_ARGS)