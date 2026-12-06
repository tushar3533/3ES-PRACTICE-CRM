import base64
import hashlib
import hmac
import json
import secrets
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, record_audit, resolve_practice_scope
from app.models.crm_models import (
    Practice,
    Client,
    User,
    XeroConnection,
    XeroContact,
    XeroInvoice,
    XeroSyncLog,
)
from app.services.xero_service import (
    encrypt_token, exchange_authorization_code, get_authorization_url,
    get_valid_access_token, get_xero_connections, xero_api_get,
)

router = APIRouter(prefix="/xero", tags=["Xero Integration"])


def _practice_id(
    user: User,
    requested_practice_id: int | None = None,
) -> int:
    if user.role not in {"admin", "practice"}:
        raise HTTPException(status_code=403, detail="Not authorized")

    practice_id = resolve_practice_scope(user, requested_practice_id)

    if practice_id is None:
        raise HTTPException(
            status_code=403,
            detail="Admin must select a practice to access Xero",
        )

    return practice_id


def create_oauth_state(user_id: int, practice_id: int) -> str:
    payload = {"user_id": user_id, "practice_id": practice_id, "issued_at": int(time.time()), "nonce": secrets.token_urlsafe(24)}
    raw = json.dumps(payload, separators=(",", ":")).encode()
    encoded = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    signature = hmac.new(settings.SECRET_KEY.encode(), encoded.encode(), hashlib.sha256).digest()
    return f"{encoded}.{base64.urlsafe_b64encode(signature).decode().rstrip('=')}"


def verify_oauth_state(state: str) -> dict:
    try:
        encoded, supplied_signature = state.split(".", 1)
        expected = hmac.new(settings.SECRET_KEY.encode(), encoded.encode(), hashlib.sha256).digest()
        padding = "=" * ((4 - len(supplied_signature) % 4) % 4)
        supplied = base64.urlsafe_b64decode((supplied_signature + padding).encode())
        if not hmac.compare_digest(expected, supplied):
            raise ValueError("Bad signature")
        padding = "=" * ((4 - len(encoded) % 4) % 4)
        payload = json.loads(base64.urlsafe_b64decode((encoded + padding).encode()))
        age = int(time.time()) - int(payload["issued_at"])
        if age < 0 or age > 600 or not payload.get("nonce"):
            raise ValueError("Expired state")
        return payload
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid or expired Xero OAuth state") from exc


def _frontend_redirect(result: str):
    base = settings.XERO_FRONTEND_RETURN_URL
    sep = "&" if "?" in base else "?"
    return RedirectResponse(f"{base}{sep}{urlencode({'xero_status': result})}", status_code=303)


def _parse_xero_date(value):
    if not value:
        return None
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    text = str(value)
    if text.startswith("/Date("):
        try:
            millis = int(text[6:].split("+", 1)[0].split(")", 1)[0])
            return datetime.fromtimestamp(millis / 1000, tz=timezone.utc).date()
        except Exception:
            return None
    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
    except ValueError:
        try:
            return date.fromisoformat(text[:10])
        except ValueError:
            return None


def _contact_email(contact: dict):
    return (contact.get("EmailAddress") or "").strip().lower() or None


def _contact_phone(contact: dict):
    phones = contact.get("Phones") or []
    for item in phones:
        value = (item.get("PhoneNumber") or "").strip()
        if value:
            return value[:50]
    return None


def _match_client_by_email(db: Session, practice_id: int, email: str | None):
    if not email:
        return None
    matches = db.query(Client).filter(Client.practice_id == practice_id, Client.email.ilike(email)).limit(2).all()
    return matches[0] if len(matches) == 1 else None


@router.get("/connect")
def connect_xero(
    practice_id: int | None = Query(None, ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not settings.XERO_CLIENT_ID or not settings.XERO_CLIENT_SECRET:
        raise HTTPException(
            status_code=503,
            detail="Xero credentials not configured",
        )

    selected_practice_id = _practice_id(current_user, practice_id)

    practice = (
        db.query(Practice)
        .filter(Practice.id == selected_practice_id)
        .first()
    )

    if not practice:
        raise HTTPException(status_code=404, detail="Practice not found")

    state = create_oauth_state(current_user.id, selected_practice_id)

    return {
        "authorization_url": get_authorization_url(state)
    }


@router.get("/callback")
def xero_callback(
    code: str | None = Query(None),
    state: str | None = Query(None),
    error: str | None = Query(None),
    db: Session = Depends(get_db),
):
    if error:
        return _frontend_redirect("cancelled")

    if not code or not state:
        return _frontend_redirect("failed")

    try:
        payload = verify_oauth_state(state)

        try:
            selected_practice_id = int(payload["practice_id"])
            user_id = int(payload["user_id"])
        except (KeyError, TypeError, ValueError):
            return _frontend_redirect("unauthorized")

        if selected_practice_id <= 0:
            return _frontend_redirect("unauthorized")

        user = (
            db.query(User)
            .filter(
                User.id == user_id,
                User.status == "active",
            )
            .first()
        )

        if not user or user.role not in {"admin", "practice"}:
            return _frontend_redirect("unauthorized")

        # Practice users can connect only their assigned practice.
        if (
            user.role == "practice"
            and user.practice_id != selected_practice_id
        ):
            return _frontend_redirect("unauthorized")

        # Admins must select an existing practice.
        practice = (
            db.query(Practice)
            .filter(Practice.id == selected_practice_id)
            .first()
        )

        if not practice:
            return _frontend_redirect("unauthorized")

        token_data = exchange_authorization_code(code)

        access = token_data.get("access_token")
        refresh = token_data.get("refresh_token")

        if not access or not refresh:
            return _frontend_redirect("failed")

        tenants = get_xero_connections(access)

        if not tenants:
            return _frontend_redirect("no_tenant")

        expires_at = datetime.now(timezone.utc) + timedelta(
            seconds=int(token_data.get("expires_in", 1800))
        )

        for tenant in tenants:
            tenant_id = tenant.get("tenantId")

            if not tenant_id:
                continue

            row = (
                db.query(XeroConnection)
                .filter(
                    XeroConnection.practice_id == selected_practice_id,
                    XeroConnection.tenant_id == tenant_id,
                )
                .first()
            )

            if row is None:
                row = XeroConnection(
                    practice_id=selected_practice_id,
                    tenant_id=tenant_id,
                )
                db.add(row)

            row.connected_by_user_id = user.id
            row.tenant_name = (
                tenant.get("tenantName") or "Xero organisation"
            )
            row.access_token = encrypt_token(access)
            row.refresh_token = encrypt_token(refresh)
            row.expires_at = expires_at
            row.scopes = settings.XERO_SCOPES
            row.status = "connected"

        db.commit()
        return _frontend_redirect("connected")

    except Exception:
        db.rollback()
        return _frontend_redirect("failed")


@router.get("/connections")
def list_xero_connections(
    practice_id: int | None = Query(None, ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _practice_id(current_user, practice_id)
    rows = db.query(XeroConnection).filter(XeroConnection.practice_id == pid).order_by(XeroConnection.id.desc()).all()
    return [{"id": x.id, "tenant_name": x.tenant_name, "status": x.status, "scopes": x.scopes, "last_sync_at": x.last_sync_at, "created_at": x.created_at} for x in rows]


@router.delete("/connections/{connection_id}")
def disconnect_xero(
    connection_id: int,
    practice_id: int | None = Query(None, ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _practice_id(current_user, practice_id)
    row = db.query(XeroConnection).filter(XeroConnection.id == connection_id, XeroConnection.practice_id == pid).first()
    if not row:
        raise HTTPException(status_code=404, detail="Xero connection not found")
    row.access_token = None
    row.refresh_token = None
    row.status = "disconnected"
    db.commit()
    return {"message": "Xero connection disconnected; imported records were retained"}


@router.get("/contacts")
def list_xero_contacts(
    practice_id: int | None = Query(None, ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _practice_id(current_user, practice_id)
    rows = db.query(XeroContact).filter(XeroContact.practice_id == pid).order_by(XeroContact.id.desc()).limit(500).all()
    return [{"id": r.id, "connection_id": r.connection_id, "contact_id": r.contact_id, "customer_name": r.customer_name, "email": r.email, "phone": r.phone, "client_id": r.client_id, "status": r.status} for r in rows]


@router.post("/contacts/{contact_row_id}/match")
def match_xero_contact(
    contact_row_id: int,
    client_id: int = Query(...),
    practice_id: int | None = Query(None, ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _practice_id(current_user, practice_id)
    contact = db.query(XeroContact).filter(XeroContact.id == contact_row_id, XeroContact.practice_id == pid).first()
    client = db.query(Client).filter(Client.id == client_id, Client.practice_id == pid).first()
    if not contact or not client:
        raise HTTPException(status_code=404, detail="Xero contact or CRM client not found in this practice")
    contact.client_id = client.id
    contact.status = "matched"
    db.query(XeroInvoice).filter(XeroInvoice.practice_id == pid, XeroInvoice.connection_id == contact.connection_id, XeroInvoice.xero_contact_id == contact.contact_id).update({XeroInvoice.client_id: client.id}, synchronize_session=False)
    db.commit()
    record_audit(db, user=current_user, action="MATCH_XERO_CONTACT", entity_type="xero_contact", entity_id=str(contact.id), practice_id=pid)
    return {"message": "Xero contact linked to CRM client", "contact_id": contact.id, "client_id": client.id}


@router.post("/sync")
def sync_xero(
    connection_id: int = Query(...),
    practice_id: int | None = Query(None, ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _practice_id(current_user, practice_id)
    connection = db.query(XeroConnection).filter(XeroConnection.id == connection_id, XeroConnection.practice_id == pid, XeroConnection.status == "connected").first()
    if not connection:
        raise HTTPException(status_code=404, detail="Connected Xero organisation not found")

    log = XeroSyncLog(practice_id=pid, connection_id=connection.id, sync_type="contacts_and_invoices", status="running", records_synced=0, started_at=datetime.now(timezone.utc))
    db.add(log)
    db.commit()
    synced = 0
    try:
        token = get_valid_access_token(db, connection)
        # Import contacts first so invoice rows can be linked in the same sync.
        contacts_by_id = {}
        for page in range(1, 51):
            payload = xero_api_get(token, connection.tenant_id, "/Contacts", {"page": page})
            batch = payload.get("Contacts") or []
            if not batch:
                break
            for item in batch:
                external_id = item.get("ContactID")
                name = (item.get("Name") or "Unnamed Xero contact").strip()
                if not external_id:
                    continue
                email, phone = _contact_email(item), _contact_phone(item)
                row = db.query(XeroContact).filter(XeroContact.connection_id == connection.id, XeroContact.contact_id == external_id).first()
                if row is None:
                    row = XeroContact(practice_id=pid, connection_id=connection.id, contact_id=external_id, customer_name=name)
                    db.add(row)
                row.customer_name, row.email, row.phone = name[:255], email, phone
                if not row.client_id:
                    matched = _match_client_by_email(db, pid, email)
                    if matched:
                        row.client_id, row.status = matched.id, "matched"
                    else:
                        row.status = "unmatched"
                contacts_by_id[external_id] = row
                synced += 1
            if len(batch) < 100:
                break

        for page in range(1, 51):
            payload = xero_api_get(token, connection.tenant_id, "/Invoices", {"page": page, "where": 'Type=="ACCREC"'})
            batch = payload.get("Invoices") or []
            if not batch:
                break
            for item in batch:
                external_id = item.get("InvoiceID")
                if not external_id:
                    continue
                issue_date = _parse_xero_date(item.get("DateString") or item.get("Date"))
                due_date = _parse_xero_date(item.get("DueDateString") or item.get("DueDate"))
                # CRM schema requires both dates; skip malformed/incomplete Xero records rather than invent dates.
                if not issue_date or not due_date:
                    continue
                contact = item.get("Contact") or {}
                contact_id = contact.get("ContactID")
                linked_contact = contacts_by_id.get(contact_id) if contact_id else None
                if linked_contact is None and contact_id:
                    linked_contact = db.query(XeroContact).filter(XeroContact.connection_id == connection.id, XeroContact.contact_id == contact_id).first()
                row = db.query(XeroInvoice).filter(XeroInvoice.connection_id == connection.id, XeroInvoice.xero_invoice_id == external_id).first()
                if row is None:
                    row = XeroInvoice(practice_id=pid, connection_id=connection.id, xero_invoice_id=external_id, invoice_number=(item.get("InvoiceNumber") or external_id)[:60], issue_date=issue_date, due_date=due_date)
                    db.add(row)
                row.xero_contact_id = contact_id
                row.client_id = linked_contact.client_id if linked_contact else None
                row.invoice_number = (item.get("InvoiceNumber") or external_id)[:60]
                row.issue_date, row.due_date = issue_date, due_date
                row.subtotal = float(item.get("SubTotal") or 0)
                row.vat_amount = float(item.get("TotalTax") or 0)
                row.total_amount = float(item.get("Total") or 0)
                row.paid_amount = float(item.get("AmountPaid") or 0)
                row.currency = (item.get("CurrencyCode") or "GBP")[:10]
                row.status = (item.get("Status") or "UNKNOWN")[:30]
                row.xero_sync_status = "synced"
                synced += 1
            if len(batch) < 100:
                break

        connection.last_sync_at = datetime.now(timezone.utc)
        log.status = "success"
        log.records_synced = synced
        log.completed_at = datetime.now(timezone.utc)
        log.message = "Xero contacts and sales invoices imported (read-only)"
        db.commit()
        record_audit(db, user=current_user, action="SYNC_XERO", entity_type="xero_connection", entity_id=str(connection.id), details=f"records_synced={synced}", practice_id=pid)
        return {"status": "success", "records_synced": synced, "connection_id": connection.id}
    except Exception as exc:
        db.rollback()
        failed = db.query(XeroSyncLog).filter(XeroSyncLog.id == log.id).first()
        if failed:
            failed.status = "failed"
            failed.records_synced = synced
            failed.message = str(exc)[:1000]
            failed.completed_at = datetime.now(timezone.utc)
            db.commit()
        raise HTTPException(status_code=502, detail=f"Xero sync failed: {str(exc)[:300]}") from exc


@router.get("/sync-logs")
def list_xero_sync_logs(
    practice_id: int | None = Query(None, ge=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    pid = _practice_id(current_user, practice_id)
    rows = db.query(XeroSyncLog).filter(XeroSyncLog.practice_id == pid).order_by(XeroSyncLog.id.desc()).limit(100).all()
    return [{"id": r.id, "connection_id": r.connection_id, "sync_type": r.sync_type, "status": r.status, "records_synced": r.records_synced, "message": r.message, "started_at": r.started_at, "completed_at": r.completed_at} for r in rows]
