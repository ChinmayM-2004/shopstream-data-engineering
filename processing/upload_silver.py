
import os
from pathlib import Path

import boto3
from dotenv import load_dotenv


load_dotenv()

SILVER_DIR = Path("data/silver")

DATASETS = [
    "customers",
    "products",
    "orders",
    "order_items",
    "payments"
]


def get_s3_client():

    return boto3.client(
        "s3",
        endpoint_url=os.getenv("MINIO_ENDPOINT"),
        aws_access_key_id=os.getenv("MINIO_ROOT_USER"),
        aws_secret_access_key=os.getenv("MINIO_ROOT_PASSWORD"),
        region_name="us-east-1"
    )


def upload_silver_dataset(s3, bucket, dataset):

    local_path = SILVER_DIR / dataset

    if not local_path.exists():
        raise FileNotFoundError(f"Silver dataset missing: {local_path}")

    parquet_files = list(local_path.rglob("*.parquet"))

    if not parquet_files:
        raise FileNotFoundError(f"No Parquet files found in {local_path}")

    for file_path in parquet_files:

        relative_path = file_path.relative_to(local_path)

        object_key = f"silver/{dataset}/{relative_path.as_posix()}"

        s3.upload_file(
            str(file_path),
            bucket,
            object_key
        )

        print(f"Uploaded: {object_key}")


def main():

    bucket = os.getenv("MINIO_BUCKET")

    if not bucket:
        raise ValueError("MINIO_BUCKET is missing from .env")

    s3 = get_s3_client()

    print("\n================================")
    print("UPLOADING SILVER DATA TO MINIO")
    print("================================")

    for dataset in DATASETS:

        print(f"\nUploading {dataset}...")

        upload_silver_dataset(
            s3,
            bucket,
            dataset
        )

    print("\n================================")
    print("SILVER UPLOAD COMPLETED")
    print("================================")


if __name__ == "__main__":
    main()
