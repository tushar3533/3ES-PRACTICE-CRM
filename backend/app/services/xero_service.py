from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx
from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.crm_models import XeroConnection

XERO_AUTHORIZE_URL = "https://login.xero.com/identity/connect/authorize"
XERO_TOKEN_URL = "https://identity.xero.com/connect/token"
XERO_CONNECTIONS_URL = "https://api.xero.com/connections"
XERO_API_BASE = "https://api.xero.com/api.xro/2.0"


def _fernet() -> Fernet:
    key = settings.XERO_TOKEN_ENCRYPTION_KEY
    if not key:
        raise RuntimeError("XERO_TOKEN_ENCRYPTION_KEY is not configured")
    return Fernet(key.encode())


def encrypt_token(token: str) -> str:
    return _fernet().encrypt(token.encode()).decode()


def decrypt_token(encrypted_token: str) -> str:
    try:
        return _fernet().decrypt(encrypted_token.encode()).decode()
    except InvalidToken as exc:
        raise RuntimeError("Unable to decrypt Xero token; check the existing encryption key") from exc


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
            data={"grant_type": "authorization_code", "code": code, "redirect_uri": settings.XERO_REDIRECT_URI},
            auth=(settings.XERO_CLIENT_ID, settings.XERO_CLIENT_SECRET),
        )
        response.raise_for_status()
        return response.json()


def refresh_access_token(refresh_token: str) -> dict:
    with httpx.Client(timeout=30.0) as client:
        response = client.post(
            XERO_TOKEN_URL,
            data={"grant_type": "refresh_token", "refresh_token": refresh_token},
            auth=(settings.XERO_CLIENT_ID, settings.XERO_CLIENT_SECRET),
        )
        response.raise_for_status()
        return response.json()


def get_xero_connections(access_token: str) -> list:
    with httpx.Client(timeout=30.0) as client:
        response = client.get(XERO_CONNECTIONS_URL, headers={"Authorization": f"Bearer {access_token}"})
        response.raise_for_status()
        return response.json()


def xero_api_get(access_token: str, tenant_id: str, endpoint: str, params=None) -> dict:
    if not endpoint.startswith("/"):
        raise ValueError("Xero endpoint must start with /")
    with httpx.Client(timeout=60.0) as client:
        response = client.get(
            f"{XERO_API_BASE}{endpoint}",
            headers={"Authorization": f"Bearer {access_token}", "Xero-tenant-id": tenant_id, "Accept": "application/json"},
            params=params or {},
        )
        response.raise_for_status()
        return response.json()


def get_valid_access_token(db: Session, connection: XeroConnection) -> str:
    """Refresh the expiring token and persist both rotated tokens."""
    if not connection.access_token or not connection.refresh_token:
        raise RuntimeError("Xero connection has no stored tokens")

    now = datetime.now(timezone.utc)
    expires_at = connection.expires_at
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at and expires_at > now + timedelta(minutes=5):
        return decrypt_token(connection.access_token)

    # Lock the row and re-check after acquiring the lock to reduce concurrent refreshes.
    locked = db.query(XeroConnection).filter(XeroConnection.id == connection.id).with_for_update().first()
    if not locked or not locked.access_token or not locked.refresh_token:
        raise RuntimeError("Xero connection is no longer available")
    expires_at = locked.expires_at
    if expires_at and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if expires_at and expires_at > now + timedelta(minutes=5):
        return decrypt_token(locked.access_token)

    token_data = refresh_access_token(decrypt_token(locked.refresh_token))
    access = token_data.get("access_token")
    refresh = token_data.get("refresh_token")
    if not access or not refresh:
        raise RuntimeError("Xero refresh response did not include both tokens")
    locked.access_token = encrypt_token(access)
    locked.refresh_token = encrypt_token(refresh)
    locked.expires_at = now + timedelta(seconds=int(token_data.get("expires_in", 1800)))
    locked.status = "connected"
    db.commit()
    return access
