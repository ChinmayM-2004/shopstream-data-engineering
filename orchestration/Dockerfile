
FROM apache/airflow:3.4.0-python3.12

USER root

# Install Java 21
RUN apt-get update \
    && apt-get install -y --no-install-recommends openjdk-21-jre-headless \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

ENV JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64
ENV PATH="${JAVA_HOME}/bin:${PATH}"

USER airflow

COPY orchestration/requirements-airflow.txt /requirements-airflow.txt

# Increase download timeout for large packages such as PySpark
RUN pip --default-timeout=300 --retries=10 install --no-cache-dir \
    "apache-airflow==3.4.0" \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.12.txt" \
    && pip --default-timeout=300 --retries=10 install --no-cache-dir \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.0/constraints-3.12.txt" \
    -r /requirements-airflow.txt
