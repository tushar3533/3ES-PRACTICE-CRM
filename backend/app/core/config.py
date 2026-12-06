import os
from functools import lru_cache


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "3ES Practice Intelligence CRM")
    APP_VERSION: str = os.getenv("APP_VERSION", "3.0.0-laravel13-migrated")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    API_V1_PREFIX: str = "/api/v1"

    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-this-secret-key-in-production-min-32-chars")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "480"))

    DATABASE_URL: str = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://crm_user:crm_password@db:3306/es_crm?charset=utf8mb4",
    )

    UPLOAD_DIR: str = os.getenv("UPLOAD_DIR", os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads"))
    CORS_ORIGINS: list[str] = [
        o.strip()
        for o in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:5173").split(",")
        if o.strip()
    ]
    BOOTSTRAP_SETUP_TOKEN: str = os.getenv("BOOTSTRAP_SETUP_TOKEN", "")

    SMTP_HOST: str = os.getenv("SMTP_HOST", "")
    SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587") or "587")
    SMTP_USER: str = os.getenv("SMTP_USER", "")
    SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
    SMTP_FROM: str = os.getenv("SMTP_FROM", "")
    
    # Xero Integration
    XERO_CLIENT_ID: str = os.getenv("XERO_CLIENT_ID", "")
    XERO_CLIENT_SECRET: str = os.getenv("XERO_CLIENT_SECRET", "")
    XERO_REDIRECT_URI: str = os.getenv(
        "XERO_REDIRECT_URI",
        "http://localhost:8000/api/v1/xero/callback"
    )
    XERO_FRONTEND_RETURN_URL: str = os.getenv(
        "XERO_FRONTEND_RETURN_URL",
        "http://localhost:3000/practice/xero"
    )
    XERO_SCOPES: str = os.getenv(
        "XERO_SCOPES",
        "openid profile email offline_access accounting.contacts.read accounting.invoices.read"
    )
    XERO_TOKEN_ENCRYPTION_KEY: str = os.getenv(
        "XERO_TOKEN_ENCRYPTION_KEY",
        ""
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
