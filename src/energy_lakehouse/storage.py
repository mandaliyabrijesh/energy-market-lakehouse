import json
import os
from datetime import UTC, datetime

import boto3
from botocore.exceptions import ClientError

BUCKET = os.getenv("BRONZE_BUCKET", "bronze")


def s3_client():
    return boto3.client(
        "s3",
        endpoint_url=os.environ["S3_ENDPOINT_URL"],
        aws_access_key_id=os.environ["S3_ACCESS_KEY"],
        aws_secret_access_key=os.environ["S3_SECRET_KEY"],
        region_name="us-east-1",
    )


def ensure_bucket(client, bucket: str = BUCKET) -> None:
    try:
        client.head_bucket(Bucket=bucket)
    except ClientError:
        client.create_bucket(Bucket=bucket)


def bronze_key(source: str, dataset: str, start: str, end: str, tag: str = "") -> str:
    loaded = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    suffix = f"_{tag}" if tag else ""
    return f"{source}/{dataset}/start_date={start}/{start}_{end}{suffix}_{loaded}.json"


def write_json(source: str, dataset: str, start: str, end: str, payload: dict, tag: str = "") -> str:
    client = s3_client()
    ensure_bucket(client)
    key = bronze_key(source, dataset, start, end, tag)
    client.put_object(
        Bucket=BUCKET, Key=key, Body=json.dumps(payload).encode(), ContentType="application/json"
    )
    return key
