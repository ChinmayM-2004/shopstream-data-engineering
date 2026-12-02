import os
import boto3

from pathlib import Path
from dotenv import load_dotenv


load_dotenv()


MINIO_ENDPOINT = os.getenv("MINIO_ENDPOINT")
MINIO_ACCESS_KEY = os.getenv("MINIO_ROOT_USER")
MINIO_SECRET_KEY = os.getenv("MINIO_ROOT_PASSWORD")
BUCKET_NAME = os.getenv("MINIO_BUCKET")


s3_client = boto3.client(
    "s3",
    endpoint_url=MINIO_ENDPOINT,
    aws_access_key_id=MINIO_ACCESS_KEY,
    aws_secret_access_key=MINIO_SECRET_KEY,
)


GOLD_PATH = Path("data/gold")


def upload_gold_datasets():

    print("\n================================")
    print("UPLOADING GOLD DATASETS TO MINIO")
    print("================================")

    total_uploaded = 0

    for dataset_path in GOLD_PATH.iterdir():

        if not dataset_path.is_dir():
            continue

        dataset_name = dataset_path.name

        parquet_files = list(dataset_path.rglob("*.parquet"))

        for file_path in parquet_files:

            relative_path = file_path.relative_to(dataset_path)

            object_key = (
                f"gold/{dataset_name}/{relative_path}"
            )

            s3_client.upload_file(
                str(file_path),
                BUCKET_NAME,
                object_key
            )

            print(f"Uploaded: {object_key}")

            total_uploaded += 1

    print("\n================================")
    print("GOLD UPLOAD COMPLETED")
    print("Total files uploaded:", total_uploaded)
    print("================================")


if __name__ == "__main__":

    upload_gold_datasets()