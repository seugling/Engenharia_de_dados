"""Callables usados pelo DAG da PA2. Podem ser executados também fora do Airflow."""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import duckdb

from extract_orders import extract_orders

ROOT = Path(os.environ.get("NORTHMART_REPO", Path(__file__).resolve().parents[1]))


def _dbt() -> str:
    folder = Path(sys.executable).parent
    for name in ("dbt.exe", "dbt"):
        candidate = folder / name
        if candidate.is_file():
            return str(candidate)
    return "dbt"


def _dbt_env() -> dict:
    env = dict(os.environ)
    env.setdefault("PA2_DB_PATH", str(ROOT / "northmart_pa2.duckdb"))
    env.setdefault("PA2_RAW_DIR", str(ROOT / "data" / "raw" / "orders"))
    env["DBT_SEND_ANONYMOUS_USAGE_STATS"] = "false"
    env["NORTHMART_REPO"] = str(ROOT)
    return env


def extract(execution_date: str) -> None:
    date.fromisoformat(execution_date)
    extract_orders(execution_date)


def dbt_cmd(command: str, selection: str, execution_date: str) -> None:
    date.fromisoformat(execution_date)
    args = [
        _dbt(),
        command,
        "--profiles-dir",
        ".",
        "--select",
        selection,
        "--vars",
        json.dumps({"execution_date": execution_date}),
    ]
    result = subprocess.run(
        args,
        cwd=ROOT / "dbt",
        env=_dbt_env(),
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(f"dbt {command} {selection} falhou com código {result.returncode}")


def load_staging(execution_date: str) -> None:
    dbt_cmd("run", "stg_order_items", execution_date)


def test_staging(execution_date: str) -> None:
    dbt_cmd("test", "stg_order_items", execution_date)


def transform_marts(execution_date: str) -> None:
    dbt_cmd("run", "fact_order_item", execution_date)


def record_fact_count(execution_date: str) -> None:
    database = Path(os.environ.get("PA2_DB_PATH", ROOT / "northmart_pa2.duckdb"))
    with duckdb.connect(str(database), read_only=True) as con:
        count = con.execute("select count(*) from mart.fact_order_item").fetchone()[0]
    evidence = ROOT / "evidence" / "pa2_task4"
    evidence.mkdir(parents=True, exist_ok=True)
    log = evidence / "fact_counts.tsv"
    if not log.exists():
        log.write_text("execution_date\tfact_rows\n", encoding="utf-8")
    with log.open("a", encoding="utf-8") as handle:
        handle.write(f"{execution_date}\t{count}\n")
    print(f"{execution_date}: mart.fact_order_item tem {count} linhas")
