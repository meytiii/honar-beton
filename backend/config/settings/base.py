from datetime import timedelta
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parents[2]
env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="dev-insecure-secret-key-change-me")
DEBUG = False
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_spectacular",
    "apps.core",
    "apps.accounts",
    "apps.notifications",
    "apps.catalog",
    "apps.quotes",
    "apps.orders",
    "apps.billing",
    "apps.specialists",
    "apps.cms",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

DATABASES = {
    "default": env.db(
        "DATABASE_URL",
        default="postgres://honar_beton:honar_beton@localhost:5433/honar_beton",
    )
}
DATABASES["default"]["CONN_MAX_AGE"] = env.int("DB_CONN_MAX_AGE", default=60)

AUTH_USER_MODEL = "accounts.User"

LANGUAGE_CODE = "fa-ir"
TIME_ZONE = "Asia/Tehran"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REDIS_URL = env("REDIS_URL", default="redis://localhost:6380/1")
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
    }
}

CELERY_BROKER_URL = env("CELERY_BROKER_URL", default="redis://localhost:6380/0")
CELERY_RESULT_BACKEND = env("CELERY_RESULT_BACKEND", default="redis://localhost:6380/2")
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_RENDERER_CLASSES": (
        "rest_framework.renderers.JSONRenderer",
    ),
    "DEFAULT_PARSER_CLASSES": (
        "rest_framework.parsers.JSONParser",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.core.exception_handler.api_exception_handler",
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env.int("JWT_ACCESS_TOKEN_MINUTES", default=30)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env.int("JWT_REFRESH_TOKEN_DAYS", default=7)),
    "ALGORITHM": "HS256",
    "SIGNING_KEY": SECRET_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Honar-e-Beton API",
    "DESCRIPTION": "API for the Honar-e-Beton construction materials and services platform.",
    "VERSION": "1.0.0",
    "OAS_VERSION": "3.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "COMPONENT_SPLIT_REQUEST": True,
    "ENUM_NAME_OVERRIDES": {
        "QuoteRequestStatusEnum": "apps.quotes.models.QUOTE_REQUEST_STATUS_CHOICES",
        "QuoteRequestItemStatusEnum": "apps.quotes.models.QUOTE_REQUEST_ITEM_STATUS_CHOICES",
        "OrderStatusEnum": "apps.orders.models.ORDER_STATUS_CHOICES",
        "OrderShippingMethodEnum": "apps.orders.models.ORDER_SHIPPING_METHOD_CHOICES",
        "PricingTypeEnum": "apps.catalog.models.PRODUCT_VARIANT_PRICING_TYPE_CHOICES",
        "PaymentTypeEnum": "apps.billing.models.PAYMENT_TYPE_CHOICES",
        "PaymentStatusEnum": "apps.billing.models.PAYMENT_STATUS_CHOICES",
        "SpecialistTypeEnum": "apps.specialists.models.SPECIALIST_TYPE_CHOICES",
        "ProjectRequestStatusEnum": "apps.specialists.models.PROJECT_REQUEST_STATUS_CHOICES",
        "TeamLeadStatusEnum": "apps.cms.models.TEAM_LEAD_STATUS_CHOICES",
    },
}

# OTP & SMS
OTP_CODE_LENGTH = env.int("OTP_CODE_LENGTH", default=5)
OTP_TTL_SECONDS = env.int("OTP_TTL_SECONDS", default=120)
OTP_RATE_LIMIT_SECONDS = env.int("OTP_RATE_LIMIT_SECONDS", default=120)
OTP_MAX_VERIFY_ATTEMPTS = env.int("OTP_MAX_VERIFY_ATTEMPTS", default=5)
SMS_PROVIDER_CLASS = env("SMS_PROVIDER_CLASS", default="apps.accounts.sms.ConsoleSMSProvider")
SMS_IR_API_KEY = env("SMS_IR_API_KEY", default="")
SMS_IR_LINE_NUMBER = env("SMS_IR_LINE_NUMBER", default="")
SMS_IR_BASE_URL = env("SMS_IR_BASE_URL", default="https://api.sms.ir")
SMS_REQUEST_TIMEOUT_SECONDS = env.int("SMS_REQUEST_TIMEOUT_SECONDS", default=10)

# S3-compatible object storage
S3_ENDPOINT_URL = env("S3_ENDPOINT_URL", default="")
S3_REGION = env("S3_REGION", default="us-east-1")
S3_ACCESS_KEY_ID = env("S3_ACCESS_KEY_ID", default="")
S3_SECRET_ACCESS_KEY = env("S3_SECRET_ACCESS_KEY", default="")
S3_PUBLIC_BUCKET = env("S3_PUBLIC_BUCKET", default="honar-beton-public")
S3_PRIVATE_BUCKET = env("S3_PRIVATE_BUCKET", default="honar-beton-private")
S3_ADDRESSING_STYLE = env("S3_ADDRESSING_STYLE", default="path")
S3_USE_SSL = env.bool("S3_USE_SSL", default=True)
S3_PRIVATE_URL_EXPIRY_SECONDS = env.int("S3_PRIVATE_URL_EXPIRY_SECONDS", default=900)

IDEMPOTENCY_TTL_SECONDS = env.int("IDEMPOTENCY_TTL_SECONDS", default=86400)
IDEMPOTENCY_LOCK_TIMEOUT_SECONDS = env.int("IDEMPOTENCY_LOCK_TIMEOUT_SECONDS", default=30)

# Catalog bulk import/export
CATALOG_IMPORT_DIR = env(
    "CATALOG_IMPORT_DIR",
    default=str(BASE_DIR / "var" / "catalog-imports"),
)
CATALOG_IMPORT_MAX_FILE_SIZE = env.int(
    "CATALOG_IMPORT_MAX_FILE_SIZE", default=10 * 1024 * 1024
)
CATALOG_IMPORT_ASYNC_THRESHOLD = env.int("CATALOG_IMPORT_ASYNC_THRESHOLD", default=200)
# Quotes & orders
DEFAULT_QUOTE_VALIDITY_HOURS = env.int("DEFAULT_QUOTE_VALIDITY_HOURS", default=48)
DEPOSIT_PERCENTAGE = env("DEPOSIT_PERCENTAGE", default="5.00")
CELERY_BEAT_SCHEDULE = {
    "expire-overdue-quotes": {
        "task": "apps.quotes.tasks.expire_overdue_quotes_task",
        "schedule": 300.0,
    },
}

# Billing & payment gateway
PAYMENT_GATEWAY = env("PAYMENT_GATEWAY", default="zarinpal")
ZARINPAL_MERCHANT_ID = env("ZARINPAL_MERCHANT_ID", default="")
ZARINPAL_BASE_URL = env("ZARINPAL_BASE_URL", default="https://payment.zarinpal.com")
ZARINPAL_CALLBACK_URL = env("ZARINPAL_CALLBACK_URL", default="")
ZARINPAL_REQUEST_TIMEOUT_SECONDS = env.int("ZARINPAL_REQUEST_TIMEOUT_SECONDS", default=15)
PAYMENT_CALLBACK_FRONTEND_URL = env("PAYMENT_CALLBACK_FRONTEND_URL", default="")
PAYMENT_ATTACHMENT_MAX_SIZE = env.int("PAYMENT_ATTACHMENT_MAX_SIZE", default=5 * 1024 * 1024)

# Specialists
MAX_ACTIVE_SPECIALIST_REQUESTS_PER_USER = env.int(
    "MAX_ACTIVE_SPECIALIST_REQUESTS_PER_USER", default=0
)
SPECIALIST_ATTACHMENT_MAX_SIZE = env.int(
    "SPECIALIST_ATTACHMENT_MAX_SIZE", default=5 * 1024 * 1024
)
