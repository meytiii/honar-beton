import os

from .base import *  # noqa: F401,F403

DEBUG = False
SECRET_KEY = "test-secret-key-that-is-at-least-32-bytes-long"
SIMPLE_JWT = {**SIMPLE_JWT, "SIGNING_KEY": SECRET_KEY}

PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

_TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgres://honar_beton:honar_beton@localhost:5433/honar_beton",
)
_TEST_REDIS_URL = os.environ.get("TEST_REDIS_URL", "redis://127.0.0.1:6380/1")


def _postgres_ready():
    if os.environ.get("TEST_LIVE_SERVICES", "1") == "0":
        return False
    try:
        import psycopg

        with psycopg.connect(_TEST_DATABASE_URL, connect_timeout=1):
            return True
    except Exception:
        return False


def _redis_ready():
    if os.environ.get("TEST_LIVE_SERVICES", "1") == "0":
        return False
    try:
        import redis

        client = redis.Redis.from_url(
            _TEST_REDIS_URL,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        try:
            return bool(client.ping())
        finally:
            client.close()
    except Exception:
        return False


USING_LIVE_POSTGRES = _postgres_ready()
USING_LIVE_REDIS = _redis_ready()

if USING_LIVE_POSTGRES:
    DATABASES = {
        "default": {
            **env.db_url_config(_TEST_DATABASE_URL),
            "CONN_MAX_AGE": 0,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": ":memory:",
        }
    }

if USING_LIVE_REDIS:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": _TEST_REDIS_URL,
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "honar-beton-test-cache",
        }
    }

CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

SMS_PROVIDER_CLASS = "apps.accounts.sms.ConsoleSMSProvider"

S3_ENDPOINT_URL = "https://s3.example.test"
S3_REGION = "us-east-1"
S3_ACCESS_KEY_ID = "test-access-key"
S3_SECRET_ACCESS_KEY = "test-secret-key"
S3_PRIVATE_BUCKET = "honar-beton-private-test"
S3_ADDRESSING_STYLE = "path"
S3_USE_SSL = True

PAYMENT_GATEWAY = "mock"
ZARINPAL_MERCHANT_ID = "test-merchant-id"
ZARINPAL_BASE_URL = "https://payment.zarinpal.test"
PAYMENT_CALLBACK_FRONTEND_URL = ""

MAX_ACTIVE_SPECIALIST_REQUESTS_PER_USER = 0
