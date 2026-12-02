
import os
from pathlib import Path

import boto3
from dotenv import load_dotenv

from processing.spark_session import get_spark_session


# Load environment variables
load_dotenv()

DATASETS = [
    "customers",
    "products",
    "orders",
    "order_items",
    "payments"
]

BRONZE_LOCAL_DIR = Path("data/bronze")


def get_s3_client():
    """Create a connection to MinIO."""

    endpoint = os.getenv("MINIO_ENDPOINT")
    access_key = os.getenv("MINIO_ROOT_USER")
    secret_key = os.getenv("MINIO_ROOT_PASSWORD")
    bucket = os.getenv("MINIO_BUCKET")

    if not all([endpoint, access_key, secret_key, bucket]):
        raise ValueError("Missing MinIO configuration in .env")

    client = boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name="us-east-1"
    )

    return client, bucket


def download_bronze_dataset(s3, bucket, dataset):
    """Download the latest Bronze Parquet file for a dataset."""

    prefix = f"bronze/{dataset}/"

    response = s3.list_objects_v2(
        Bucket=bucket,
        Prefix=prefix
    )

    objects = response.get("Contents", [])

    if not objects:
        raise FileNotFoundError(
            f"No Bronze Parquet file found for {dataset}"
        )

    # Select the most recently modified object
    latest_object = max(
        objects,
        key=lambda obj: obj["LastModified"]
    )

    object_key = latest_object["Key"]

    BRONZE_LOCAL_DIR.mkdir(parents=True, exist_ok=True)

    local_path = BRONZE_LOCAL_DIR / f"{dataset}.parquet"

    s3.download_file(
        bucket,
        object_key,
        str(local_path)
    )

    print(f"Downloaded: {object_key}")
    print(f"Saved locally: {local_path}")

    return str(local_path)


def load_datasets_into_spark(spark):
    """Download Bronze datasets and load them into Spark."""

    s3, bucket = get_s3_client()

    dataframes = {}

    for dataset in DATASETS:

        print(f"\nLoading dataset: {dataset}")

        local_path = download_bronze_dataset(
            s3,
            bucket,
            dataset
        )

        df = spark.read.parquet(local_path)

        dataframes[dataset] = df

        print(f"Dataset: {dataset}")
        print(f"Records: {df.count()}")

        print("Schema:")
        df.printSchema()

        print("Sample records:")
        df.show(5, truncate=False)

    return dataframes


if __name__ == "__main__":

    spark = get_spark_session()

    try:
        print("\n================================")
        print("SHOPSTREAM BRONZE DATA LOADING")
        print("================================")

        dataframes = load_datasets_into_spark(spark)

        print("\n================================")
        print("BRONZE DATA LOADING COMPLETED")
        print("================================")

        print("Total datasets loaded:", len(dataframes))

        for name, df in dataframes.items():
            print(f"{name}: {df.count()} records")

    except Exception as error:
        print("\nBronze loading failed:", error)
        raise

    finally:
        spark.stop()
