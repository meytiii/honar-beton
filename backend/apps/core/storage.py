from functools import lru_cache

import boto3
from botocore.config import Config
from django.conf import settings


@lru_cache(maxsize=4)
def _build_client(endpoint_url, region_name, access_key, secret_key, addressing_style, use_ssl):
    return boto3.client(
        "s3",
        endpoint_url=endpoint_url or None,
        region_name=region_name,
        aws_access_key_id=access_key or None,
        aws_secret_access_key=secret_key or None,
        use_ssl=use_ssl,
        config=Config(signature_version="s3v4", s3={"addressing_style": addressing_style}),
    )


def _client():
    return _build_client(
        settings.S3_ENDPOINT_URL,
        settings.S3_REGION,
        settings.S3_ACCESS_KEY_ID,
        settings.S3_SECRET_ACCESS_KEY,
        settings.S3_ADDRESSING_STYLE,
        settings.S3_USE_SSL,
    )


def generate_private_url(file_key, expires_in=None):
    if not file_key or not str(file_key).strip():
        raise ValueError("file_key is required")

    max_expiry = settings.S3_PRIVATE_URL_EXPIRY_SECONDS
    expiry = max_expiry if expires_in is None else int(expires_in)
    if expiry < 1 or expiry > max_expiry:
        raise ValueError(f"expires_in must be between 1 and {max_expiry} seconds")

    key = str(file_key).strip().lstrip("/")
    if not key:
        raise ValueError("file_key is required")

    return _client().generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.S3_PRIVATE_BUCKET, "Key": key},
        ExpiresIn=expiry,
        HttpMethod="GET",
    )


def upload_private_file(file_key, content, content_type="application/octet-stream"):
    if not file_key or not str(file_key).strip():
        raise ValueError("file_key is required")
    key = str(file_key).strip().lstrip("/")
    if not key:
        raise ValueError("file_key is required")
    if isinstance(content, str):
        content = content.encode("utf-8")
    _client().put_object(
        Bucket=settings.S3_PRIVATE_BUCKET,
        Key=key,
        Body=content,
        ContentType=content_type,
    )
    return key
