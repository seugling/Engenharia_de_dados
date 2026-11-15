FROM apache/airflow:3.3.2-python3.12

USER airflow
RUN pip install --no-cache-dir \
    duckdb==2.0.0 \
    dbt-core==1.12.6 \
    dbt-duckdb==1.11.1 \
    requests==2.34.2 \
    pandas==3.1.0 \
    pyarrow==26.0.1
