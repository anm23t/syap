FROM python:3.12-slim
ENV AIRFLOW_HOME=/opt/airflow AIRFLOW__CORE__LOAD_EXAMPLES=False \
    AIRFLOW__CORE__EXECUTOR=SequentialExecutor AIRFLOW__CORE__DAGS_ARE_PAUSED_AT_CREATION=False \
    AIRFLOW__SCHEDULER__DAG_DIR_LIST_INTERVAL=20 AIRFLOW__CORE__DAGS_FOLDER=/dags \
    PYTHONDONTWRITEBYTECODE=1
RUN mkdir -p /opt/airflow && chown 10001:0 /opt/airflow && \
    pip install --no-cache-dir 'apache-airflow==2.11.0' 'psycopg2-binary==2.9.10' \
        --constraint https://raw.githubusercontent.com/apache/airflow/constraints-2.11.0/constraints-3.12.txt
USER 10001
CMD ["sh", "-ec", "airflow db migrate && exec airflow scheduler"]
