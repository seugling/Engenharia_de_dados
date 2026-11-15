"""PA2 — DAG diário NorthMart: extract → load → test (gate) → transform.

O teste corre sobre o staging. Se falhar, o mart não corre e a facto
mantém o estado anterior. DuckDB aceita um escritor: max_active_runs=1.
"""
from __future__ import annotations

import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

try:
    from airflow.sdk import DAG
except ImportError:  # Airflow 2
    from airflow import DAG

try:
    from airflow.providers.standard.operators.python import PythonOperator
except ImportError:
    from airflow.operators.python import PythonOperator

REPO = Path(os.environ.get("NORTHMART_REPO", Path(__file__).resolve().parents[2]))
SRC = REPO / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from airflow_tasks import (  # noqa: E402
    extract,
    load_staging,
    record_fact_count,
    test_staging,
    transform_marts,
)


def extract_op(**context) -> None:
    extract(context["ds"])


def load_op(**context) -> None:
    load_staging(context["ds"])


def test_op(**context) -> None:
    test_staging(context["ds"])


def transform_op(**context) -> None:
    transform_marts(context["ds"])


def log_op(**context) -> None:
    record_fact_count(context["ds"])


with DAG(
    dag_id="northmart_elt",
    description="ELT diário NorthMart (PA2): API → staging → testes → facto incremental",
    start_date=datetime(2018, 5, 1),
    end_date=datetime(2018, 5, 14, 23, 59, 59),
    schedule="@daily",
    catchup=True,
    max_active_runs=1,
    default_args={
        "owner": "northmart",
        "retries": 2,
        "retry_delay": timedelta(seconds=20),
        "depends_on_past": False,
    },
    tags=["pa2", "northmart", "elt"],
) as dag:
    extract_task = PythonOperator(task_id="extract", python_callable=extract_op)
    load_task = PythonOperator(task_id="load", python_callable=load_op, retries=0)
    test_task = PythonOperator(task_id="test", python_callable=test_op, retries=0)
    transform_task = PythonOperator(task_id="transform", python_callable=transform_op, retries=0)
    log_counts = PythonOperator(task_id="log_fact_count", python_callable=log_op, retries=0)

    extract_task >> load_task >> test_task >> transform_task >> log_counts
