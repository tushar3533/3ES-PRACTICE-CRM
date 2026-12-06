
import base64
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet, InvalidToken

from app.core.config import settings


XERO_AUTHORIZE_URL = "https://login.xero.com/identity/connect/authorize"
XERO_TOKEN_URL = "https://identity.xero.com/connect/token"
XERO_CONNECTIONS_URL = "https://api.xero.com/connections"
XERO_API_BASE = "https://api.xero.com/api.xro/2.0"


def encrypt_token(token: str) -> str:
    if not settings.XERO_TOKEN_ENCRYPTION_KEY:
        raise RuntimeError("Xero token encryption key is not configured")
    fernet = Fernet(settings.XERO_TOKEN_ENCRYPTION_KEY.encode())
    return fernet.encrypt(token.encode()).decode()


def decrypt_token(encrypted_token: str) -> str:
    if not settings.XERO_TOKEN_ENCRYPTION_KEY:
        raise RuntimeError("Xero token encryption key is not configured")
    try:
        fernet = Fernet(settings.XERO_TOKEN_ENCRYPTION_KEY.encode())
        return fernet.decrypt(encrypted_token.encode()).decode()
    except InvalidToken as exc:
        raise RuntimeError("Unable to decrypt Xero token") from exc


def get_authorization_url(state: str) -> str:
    params = {
        "response_type": "code",
        "client_id": settings.XERO_CLIENT_ID,
        "redirect_uri": settings.XERO_REDIRECT_URI,
        "scope": settings.XERO_SCOPES,
        "state": state,
    }
    return f"{XERO_AUTHORIZE_URL}?{urlencode(params)}"


def exchange_authorization_code(code: str) -> dict:
    with httpx.Client(timeout=30.0) as client:
        response = client.post(
            XERO_TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": settings.XERO_REDIRECT_URI,
            },
            auth=(settings.XERO_CLIENT_ID, settings.XERO_CLIENT_SECRET),
        )
        response.raise_for_status()
        return response.json()


def refresh_access_token(refresh_token: str) -> dict:
    with httpx.Client(timeout=30.0) as client:
        response = client.post(
            XERO_TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
            },
            auth=(settings.XERO_CLIENT_ID, settings.XERO_CLIENT_SECRET),
        )
        response.raise_for_status()
        return response.json()


def get_xero_connections(access_token: str) -> list:
    with httpx.Client(timeout=30.0) as client:
        response = client.get(
            XERO_CONNECTIONS_URL,
            headers={"Authorization": f"Bearer {access_token}"},
        )
        response.raise_for_status()
        return response.json()


def xero_api_get(access_token: str, tenant_id: str, endpoint: str, params=None) -> dict:
    if not endpoint.startswith("/"):
        raise ValueError("Xero endpoint must start with /")

    with httpx.Client(timeout=60.0) as client:
        response = client.get(
            f"{XERO_API_BASE}{endpoint}",
            headers={
                "Authorization": f"Bearer {access_token}",
                "Xero-tenant-id": tenant_id,
                "Accept": "application/json",
            },
            params=params or {},
        )
        response.raise_for_status()
        return response.json()
