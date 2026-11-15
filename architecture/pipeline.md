# PA2 — Pipeline ELT NorthMart

Uma DAG Airflow, um gate de qualidade. O lote só chega à facto se os testes
dbt do staging passarem. As dimensões do PA1 não são reconstruídas.

```mermaid
flowchart LR
  api["REST API<br/>localhost:8000/orders"]
  raw["data/raw/orders/date=YYYY-MM-DD<br/>page-*.json"]
  stg["staging.stg_order_items"]
  tests["dbt test<br/>unicidade, nulos, FK, intervalos, regras"]
  fact["mart.fact_order_item<br/>incremental delete+insert"]
  dims["dimensões PA1<br/>date, customer, product, seller, status"]

  api -->|"extract (HTTP + retries 503)"| raw
  raw -->|"load (dbt run stg)"| stg
  stg --> tests
  tests -->|pass| fact
  tests -->|"fail: DAG pára"| stop["facto inalterada"]
  dims --> fact
```

Tarefas da DAG `northmart_elt`:

1. **extract** — pagina a API do dia, grava as respostas HTTP sem as alterar.
2. **load** — `dbt run --select stg_order_items` (tipos e limpeza mínima).
3. **test** — gate: `dbt test --select stg_order_items`.
4. **transform** — `dbt run --select fact_order_item` (incremental).
5. **log_fact_count** — conta linhas da facto para evidência de idempotência.

`max_active_runs=1` porque o DuckDB só aceita um escritor.
