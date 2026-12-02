
import os
from io import BytesIO
from pathlib import Path
from datetime import datetime, timezone

import boto3
import pandas as pd

from botocore.client import Config
from botocore.exceptions import ClientError
from dotenv import load_dotenv


# --------------------------------------------------
# Configuration
# --------------------------------------------------

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent
SOURCE_DIR = BASE_DIR / "data" / "generated"

MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT")
MINIO_ROOT_USER = os.getenv("MINIO_ROOT_USER")
MINIO_ROOT_PASSWORD = os.getenv("MINIO_ROOT_PASSWORD")
BUCKET_NAME = os.getenv("MINIO_BUCKET", "shopstream")

DATASETS = [
    "customers",
    "products",
    "orders",
    "order_items",
    "payments"
]


# --------------------------------------------------
# Create S3 Client
# --------------------------------------------------

def create_minio_client():

    required_values = {
        "MINIO_ENDPOINT": MINIO_ENDPOINT,
        "MINIO_ROOT_USER": MINIO_ROOT_USER,
        "MINIO_ROOT_PASSWORD": MINIO_ROOT_PASSWORD
    }

    missing = [
        key for key, value in required_values.items()
        if not value
    ]

    if missing:
        raise ValueError(
            f"Missing environment variables: {', '.join(missing)}"
        )

    client = boto3.client(
        "s3",
        endpoint_url=MINIO_ENDPOINT,
        aws_access_key_id=MINIO_ROOT_USER,
        aws_secret_access_key=MINIO_ROOT_PASSWORD,
        region_name="us-east-1",
        config=Config(
            signature_version="s3v4",
            s3={"addressing_style": "path"}
        )
    )

    return client


# --------------------------------------------------
# Create Bucket If It Does Not Exist
# --------------------------------------------------

def create_bucket(s3_client):

    response = s3_client.list_buckets()

    existing_buckets = [
        bucket["Name"] for bucket in response.get("Buckets", [])
    ]

    if BUCKET_NAME not in existing_buckets:

        s3_client.create_bucket(
            Bucket=BUCKET_NAME
        )

        print(f"Created bucket: {BUCKET_NAME}")

    else:
        print(f"Bucket already exists: {BUCKET_NAME}")


# --------------------------------------------------
# Read CSV Dataset
# --------------------------------------------------

def read_dataset(dataset_name):

    file_path = SOURCE_DIR / f"{dataset_name}.csv"

    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    dataframe = pd.read_csv(file_path)

    if dataframe.empty:
        raise ValueError(
            f"Dataset is empty: {dataset_name}"
        )

    return dataframe


# --------------------------------------------------
# Convert CSV DataFrame To Parquet
# --------------------------------------------------

def convert_to_parquet(dataframe):

    parquet_buffer = BytesIO()

    dataframe.to_parquet(
        parquet_buffer,
        engine="pyarrow",
        index=False
    )

    parquet_buffer.seek(0)

    return parquet_buffer


# --------------------------------------------------
# Upload Dataset To Bronze Layer
# --------------------------------------------------

def upload_dataset(s3_client, dataset_name):

    print(f"\nProcessing dataset: {dataset_name}")

    dataframe = read_dataset(dataset_name)

    ingestion_time = datetime.now(timezone.utc)

    # Add ingestion metadata
    dataframe["etl_source"] = "shopstream_batch"
    dataframe["ingestion_timestamp"] = ingestion_time.isoformat()
    dataframe["ingestion_date"] = ingestion_time.date().isoformat()

    # Convert CSV data into Parquet
    parquet_buffer = convert_to_parquet(dataframe)

    # Create Bronze layer object key
    object_key = (
        f"bronze/{dataset_name}/"
        f"ingestion_date={ingestion_time.date().isoformat()}/"
        f"{dataset_name}.parquet"
    )

    # Upload to object storage
    s3_client.put_object(
        Bucket=BUCKET_NAME,
        Key=object_key,
        Body=parquet_buffer.getvalue(),
        ContentType="application/octet-stream"
    )

    print(f"Uploaded: {object_key}")
    print(f"Records: {len(dataframe)}")
    print(f"Size: {len(parquet_buffer.getvalue()) / 1024:.2f} KB")


# --------------------------------------------------
# Verify Bronze Layer
# --------------------------------------------------

def verify_uploads(s3_client):

    print("\nVerifying Bronze layer uploads...")

    response = s3_client.list_objects_v2(
        Bucket=BUCKET_NAME,
        Prefix="bronze/"
    )

    objects = response.get("Contents", [])

    if not objects:
        raise RuntimeError(
            "No objects found in the Bronze layer."
        )

    for obj in objects:
        print(
            f"{obj['Key']} - "
            f"{obj['Size'] / 1024:.2f} KB"
        )

    print(f"\nTotal uploaded objects: {len(objects)}")


# --------------------------------------------------
# Main Execution
# --------------------------------------------------

def main():

    print("=" * 55)
    print("SHOPSTREAM - BATCH DATA INGESTION")
    print("=" * 55)

    s3_client = create_minio_client()

    print("\nConnecting to object storage...")

    s3_client.list_buckets()

    print("Connection successful!")

    create_bucket(s3_client)

    for dataset in DATASETS:
        upload_dataset(s3_client, dataset)

    verify_uploads(s3_client)

    print("\n" + "=" * 55)
    print("BATCH INGESTION COMPLETED SUCCESSFULLY")
    print("=" * 55)


if __name__ == "__main__":
    try:
        main()

    except (ClientError, FileNotFoundError, ValueError, RuntimeError) as error:
        print(f"\nINGESTION FAILED: {error}")
        raise
