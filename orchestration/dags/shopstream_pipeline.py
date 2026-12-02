
from datetime import datetime, timedelta
from pathlib import Path
import os
import subprocess
import sys

from airflow.sdk import dag, task


PROJECT_DIR = Path("/opt/airflow/shopstream")


def run_pipeline_script(script_path: str):
    """
    Execute an existing ShopStream pipeline script
    as a separate subprocess.
    """

    full_path = PROJECT_DIR / script_path

    if not full_path.exists():
        raise FileNotFoundError(
            f"Pipeline script not found: {full_path}"
        )

    print("=" * 65)
    print(f"Starting pipeline script: {script_path}")
    print("=" * 65)

    environment = os.environ.copy()

    result = subprocess.run(
        [sys.executable, "-u", str(full_path)],
        cwd=str(PROJECT_DIR),
        env=environment,
        check=True
    )

    print("=" * 65)
    print(f"Successfully completed: {script_path}")
    print("=" * 65)

    return result.returncode


@dag(
    dag_id="shopstream_ecommerce_pipeline",
    description="End-to-end ShopStream batch data engineering pipeline",
    start_date=datetime(2026, 12, 1),
    schedule=None,
    catchup=False,
    max_active_runs=1,
    default_args={
        "owner": "shopstream",
        "retries": 1,
        "retry_delay": timedelta(minutes=2),
    },
    tags=["shopstream", "ecommerce", "data-engineering"],
)
def shopstream_pipeline():

    @task
    def batch_ingestion():
        run_pipeline_script(
            "ingestion/batch_ingestion.py"
        )

    @task
    def download_and_verify_bronze():
        run_pipeline_script(
            "processing/bronze_to_spark.py"
        )

    @task
    def bronze_to_silver():
        run_pipeline_script(
            "processing/bronze_to_silver.py"
        )

    @task
    def upload_silver():
        run_pipeline_script(
            "processing/upload_silver.py"
        )

    @task
    def silver_to_gold():
        run_pipeline_script(
            "processing/silver_to_gold.py"
        )

    @task
    def upload_gold():
        run_pipeline_script(
            "processing/upload_gold.py"
        )

    @task
    def load_mysql_warehouse():
        run_pipeline_script(
            "warehouse/load_warehouse.py"
        )

    @task
    def validate_data_quality():
        run_pipeline_script(
            "quality/validate_warehouse.py"
        )

    ingestion = batch_ingestion()

    bronze = download_and_verify_bronze()

    silver = bronze_to_silver()

    silver_upload = upload_silver()

    gold = silver_to_gold()

    gold_upload = upload_gold()

    warehouse = load_mysql_warehouse()

    quality = validate_data_quality()

    (
        ingestion
        >> bronze
        >> silver
        >> silver_upload
        >> gold
        >> gold_upload
        >> warehouse
        >> quality
    )


shopstream_pipeline()
