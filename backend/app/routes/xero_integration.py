
import base64
import hashlib
import hmac
import json
import secrets
import time

from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, resolve_practice_scope
from app.models.crm_models import User, XeroConnection
from app.services.xero_service import (
    encrypt_token,
    exchange_authorization_code,
    get_authorization_url,
    get_xero_connections,
)

router = APIRouter(prefix="/xero", tags=["Xero Integration"])


def create_oauth_state(user_id: int, practice_id: int) -> str:
    payload = {
        "user_id": user_id,
        "practice_id": practice_id,
        "issued_at": int(time.time()),
        "nonce": secrets.token_urlsafe(24),
    }

    raw = json.dumps(payload, separators=(",", ":")).encode()
    encoded = base64.urlsafe_b64encode(raw).decode().rstrip("=")

    signature = hmac.new(
        settings.SECRET_KEY.encode(),
        encoded.encode(),
        hashlib.sha256,
    ).digest()

    signature_encoded = base64.urlsafe_b64encode(signature).decode().rstrip("=")
    return f"{encoded}.{signature_encoded}"


def verify_oauth_state(state: str) -> dict:
    try:
        encoded, supplied_signature = state.split(".", 1)

        expected_signature = hmac.new(
            settings.SECRET_KEY.encode(),
            encoded.encode(),
            hashlib.sha256,
        ).digest()

        padding = "=" * ((4 - len(supplied_signature) % 4) % 4)
        supplied = base64.urlsafe_b64decode(
            (supplied_signature + padding).encode()
        )

        if not hmac.compare_digest(expected_signature, supplied):
            raise ValueError("Invalid state signature")

        padding = "=" * ((4 - len(encoded) % 4) % 4)
        payload = json.loads(
            base64.urlsafe_b64decode((encoded + padding).encode())
        )

        age = int(time.time()) - int(payload["issued_at"])

        if age < 0 or age > 600:
            raise ValueError("OAuth state expired")

        if not payload.get("nonce"):
            raise ValueError("OAuth nonce missing")

        return payload

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail="Invalid or expired Xero OAuth state",
        ) from exc


def frontend_redirect(result: str):
    separator = "&" if "?" in settings.XERO_FRONTEND_RETURN_URL else "?"
    return RedirectResponse(
        url=f"{settings.XERO_FRONTEND_RETURN_URL}{separator}"
            f"{urlencode({'xero_status': result})}",
        status_code=303,
    )


@router.get("/connect")
def connect_xero(
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in {"admin", "practice"}:
        raise HTTPException(status_code=403, detail="Not authorized")

    if not settings.XERO_CLIENT_ID or not settings.XERO_CLIENT_SECRET:
        raise HTTPException(status_code=503, detail="Xero credentials not configured")

    practice_id = resolve_practice_scope(current_user)

    if practice_id is None:
        raise HTTPException(
            status_code=403,
            detail="User must be assigned to a practice before connecting Xero",
        )

    state = create_oauth_state(current_user.id, practice_id)

    return {
        "authorization_url": get_authorization_url(state),
        "message": "Open authorization_url to connect your Xero account",
    }


@router.get("/callback")
def xero_callback(
    code: str | None = Query(None),
    state: str | None = Query(None),
    error: str | None = Query(None),
    db: Session = Depends(get_db),
):
    if error:
        return frontend_redirect("cancelled")

    if not code or not state:
        return frontend_redirect("failed")

    try:
        payload = verify_oauth_state(state)

        user = db.query(User).filter(
            User.id == int(payload["user_id"]),
            User.status == "active",
        ).first()

        if not user or user.practice_id != int(payload["practice_id"]):
            return frontend_redirect("unauthorized")

        if user.role not in {"admin", "practice"}:
            return frontend_redirect("unauthorized")

        token_data = exchange_authorization_code(code)

        access_token = token_data["access_token"]
        refresh_token = token_data["refresh_token"]

        tenants = get_xero_connections(access_token)

        if not tenants:
            return frontend_redirect("no_tenant")

        expires_at = datetime.now(timezone.utc) + timedelta(
            seconds=int(token_data.get("expires_in", 1800))
        )

        for tenant in tenants:
            tenant_id = tenant.get("tenantId")
            if not tenant_id:
                continue

            connection = db.query(XeroConnection).filter(
                XeroConnection.practice_id == user.practice_id,
                XeroConnection.tenant_id == tenant_id,
            ).first()

            if connection is None:
                connection = XeroConnection(
                    practice_id=user.practice_id,
                    tenant_id=tenant_id,
                )
                db.add(connection)

            connection.connected_by_user_id = user.id
            connection.tenant_name = tenant.get("tenantName")
            connection.access_token = encrypt_token(access_token)
            connection.refresh_token = encrypt_token(refresh_token)
            connection.expires_at = expires_at
            connection.scopes = settings.XERO_SCOPES
            connection.status = "connected"

        db.commit()
        return frontend_redirect("connected")

    except HTTPException:
        db.rollback()
        return frontend_redirect("failed")
    except Exception:
        db.rollback()
        return frontend_redirect("failed")


@router.get("/connections")
def list_xero_connections(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role not in {"admin", "practice"}:
        raise HTTPException(status_code=403, detail="Not authorized")

    practice_id = resolve_practice_scope(current_user)

    if practice_id is None:
        raise HTTPException(status_code=403, detail="Practice assignment required")

    connections = db.query(XeroConnection).filter(
        XeroConnection.practice_id == practice_id
    ).order_by(XeroConnection.id.desc()).all()

    return [
        {
            "id": item.id,
            "tenant_name": item.tenant_name,
            "status": item.status,
            "scopes": item.scopes,
            "last_sync_at": item.last_sync_at,
            "created_at": item.created_at,
        }
        for item in connections
    ]


@router.delete("/connections/{connection_id}")
def disconnect_xero(
    connection_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if current_user.role not in {"admin", "practice"}:
        raise HTTPException(status_code=403, detail="Not authorized")

    practice_id = resolve_practice_scope(current_user)

    if practice_id is None:
        raise HTTPException(status_code=403, detail="Practice assignment required")

    connection = db.query(XeroConnection).filter(
        XeroConnection.id == connection_id,
        XeroConnection.practice_id == practice_id,
    ).first()

    if not connection:
        raise HTTPException(status_code=404, detail="Xero connection not found")

    connection.access_token = None
    connection.refresh_token = None
    connection.status = "disconnected"

    db.commit()

    return {"message": "Xero connection disconnected"}
