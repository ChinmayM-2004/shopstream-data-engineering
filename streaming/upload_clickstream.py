
import os
import boto3
from dotenv import load_dotenv

load_dotenv(".env")

LOCAL_DIR = "data/bronze/clickstream"
S3_PREFIX = "bronze/clickstream"

s3 = boto3.client(
    "s3",
    endpoint_url=os.getenv("MINIO_ENDPOINT"),
    aws_access_key_id=os.getenv("MINIO_ROOT_USER"),
    aws_secret_access_key=os.getenv("MINIO_ROOT_PASSWORD"),
)

bucket = os.getenv("MINIO_BUCKET")

if not bucket:
    raise ValueError("MINIO_BUCKET is missing from .env")

if not os.path.exists(LOCAL_DIR):
    raise FileNotFoundError(f"Clickstream directory not found: {LOCAL_DIR}")

uploaded = 0

for root, _, files in os.walk(LOCAL_DIR):
    for filename in files:
        if filename.endswith(".parquet"):
            local_path = os.path.join(root, filename)
            relative_path = os.path.relpath(local_path, LOCAL_DIR)

            object_key = f"{S3_PREFIX}/{relative_path}"

            s3.upload_file(local_path, bucket, object_key)

            print(f"Uploaded: {object_key}")
            uploaded += 1

print("\n================================")
print("Clickstream Bronze Upload Complete")
print("Files uploaded:", uploaded)
print("Bucket:", bucket)
print("================================")
