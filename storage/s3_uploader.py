import os
import uuid
from pathlib import Path

import boto3
from dotenv import load_dotenv

load_dotenv()

USE_LOCAL_STORAGE = os.getenv("USE_LOCAL_STORAGE", "true").lower() == "true"
AWS_BUCKET_NAME = os.getenv("AWS_BUCKET_NAME", "fashion-scraper-images")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")
LOCAL_IMAGE_DIR = Path("./data/images")


def _get_s3_client():
    return boto3.client(
        "s3",
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY"),
        region_name=AWS_REGION,
    )


def upload_image(image_bytes: bytes, retailer: str, product_id: str, index: int) -> str:
    """Upload image bytes and return the URL (S3 or local path)."""
    s3_key = f"products/{retailer}/{product_id}/{index}.jpg"

    if USE_LOCAL_STORAGE:
        dest = LOCAL_IMAGE_DIR / retailer / product_id
        dest.mkdir(parents=True, exist_ok=True)
        file_path = dest / f"{index}.jpg"
        file_path.write_bytes(image_bytes)
        return str(file_path)

    s3 = _get_s3_client()
    s3.put_object(
        Bucket=AWS_BUCKET_NAME,
        Key=s3_key,
        Body=image_bytes,
        ContentType="image/jpeg",
        ACL="public-read",
    )
    return f"https://{AWS_BUCKET_NAME}.s3.{AWS_REGION}.amazonaws.com/{s3_key}"
