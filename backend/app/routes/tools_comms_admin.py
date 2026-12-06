import os
import secrets
from app.services.mailer import send_smtp_email
from typing import Optional
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_client_for_portal_user, get_current_user, record_audit, require_roles, resolve_practice_scope
from app.core.security import hash_password
from app.models.crm_models import (
    AuditLog,
    AutomationExecution,
    AutomationSetting,
    ChApproveChange,
    Client,
    CustomField,
    EmailTemplate,
    IntegrationSetting,
    LoeDocument,
    MeetingReminder,
    Notification,
    OutgoingEmail,
    Practice,
    StaffPermission,
    User,
)
from app.schemas.crm_schemas import EmailSendRequest, MeetingCreate, PracticeCreate, PracticeOut, UserCreate
from app.services.demo_seed import clear_demo_data, seed_demo_data
from app.services.legacy_importer import import_legacy_laravel_sql
from app.services.automation import run_local_automation

router = APIRouter(tags=["Documents, Tools, Comms & Admin"])


def _accessible_document(db: Session, doc_id: int, user: User) -> LoeDocument:
    q = db.query(LoeDocument).filter(LoeDocument.id == doc_id)
    if user.role == "client":
        client = get_client_for_portal_user(db, user)
        if not client:
            raise HTTPException(status_code=404, detail="Document not found")
        q = q.filter(LoeDocument.client_id == client.id, LoeDocument.is_portal_visible.is_(True))
    elif user.role != "admin":
        q = q.filter(LoeDocument.practice_id == resolve_practice_scope(user))
    doc = q.first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return doc


# --- Documents, LOE Signed/Unsigned & Resources ---
@router.get("/documents")
def list_documents(
    doc_type: Optional[str] = Query(None),
    is_signed: Optional[bool] = Query(None),
    current_user: User = Depends(require_roles("admin", "practice", "staff", "client")),
    db: Session = Depends(get_db),
):
    q = db.query(LoeDocument)
    if current_user.role == "client":
        c = get_client_for_portal_user(db, current_user)
        if not c:
            return []
        q = q.filter(LoeDocument.client_id == c.id, LoeDocument.is_portal_visible == True)  # noqa: E712
    else:
        pid = resolve_practice_scope(current_user)
        if pid is not None:
            q = q.filter(LoeDocument.practice_id == pid)
    if doc_type:
        q = q.filter(LoeDocument.doc_type == doc_type)
    if is_signed is not None:
        q = q.filter(LoeDocument.is_signed == is_signed)
    return q.order_by(LoeDocument.id.desc()).all()


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    doc_type: str = Form("loe"),
    client_id: Optional[int] = Form(None),
    is_signed: bool = Form(False),
    is_portal_visible: bool = Form(True),
    current_user: User = Depends(require_roles("admin", "practice", "staff", "client")),
    db: Session = Depends(get_db),
):
    if current_user.role == "client":
        c = get_client_for_portal_user(db, current_user)
        if not c:
            raise HTTPException(status_code=403, detail="No client profile")
        if doc_type not in {"client_upload", "supporting_document"}:
            raise HTTPException(status_code=403, detail="Clients may upload supporting documents only")
        is_signed = False
        pid, client_id, is_portal_visible = c.practice_id, c.id, True
    else:
        pid = resolve_practice_scope(current_user)
        if pid is None:
            first_p = db.query(Practice).first()
            if not first_p:
                raise HTTPException(status_code=400, detail="Create a practice first")
            pid = first_p.id

        if client_id is not None:
            client = db.query(Client).filter(Client.id == client_id, Client.practice_id == pid).first()
            if not client:
                raise HTTPException(status_code=404, detail="Client not found")

    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    safe_name = os.path.basename(file.filename or "document.bin")
    dest = os.path.join(settings.UPLOAD_DIR, f"{secrets.token_hex(8)}_{safe_name}")
    content = await file.read(50 * 1024 * 1024 + 1)
    if len(content) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Documents are limited to 50 MB")
    with open(dest, "wb") as f:
        f.write(content)

    doc = LoeDocument(
        practice_id=pid,
        client_id=client_id,
        title=title.strip(),
        doc_type=doc_type,
        is_signed=is_signed,
        is_portal_visible=is_portal_visible,
        file_name=safe_name,
        file_path=dest,
        file_size=len(content),
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return doc


@router.patch("/documents/{doc_id}/sign")
def mark_document_signed(doc_id: int, current_user: User = Depends(require_roles("admin", "practice", "staff", "client")), db: Session = Depends(get_db)):
    doc = _accessible_document(db, doc_id, current_user)
    if current_user.role == "client" and doc.doc_type != "loe":
        raise HTTPException(status_code=403, detail="Only engagement letters can be signed in the client portal")
    doc.is_signed = True
    db.commit()
    db.refresh(doc)
    return doc


@router.get("/documents/{doc_id}/download")
def download_document(doc_id: int, current_user: User = Depends(require_roles("admin", "practice", "staff", "client")), db: Session = Depends(get_db)):
    doc = _accessible_document(db, doc_id, current_user)
    if not doc or not os.path.exists(doc.file_path):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(path=doc.file_path, filename=doc.file_name)


# --- Tools: Approve CH Changes, SMS Meetings, Custom Fields ---
@router.get("/tools/ch-changes")
def list_ch_changes(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(ChApproveChange)
    if pid is not None:
        q = q.filter(ChApproveChange.practice_id == pid)
    return q.order_by(ChApproveChange.id.desc()).all()


@router.patch("/tools/ch-changes/{change_id}")
def decide_ch_change(change_id: int, approval_status: str, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    if approval_status not in {"pending", "approved", "rejected"}:
        raise HTTPException(status_code=422, detail="Invalid approval status")
    ch = db.query(ChApproveChange).filter(ChApproveChange.id == change_id).first()
    if not ch:
        raise HTTPException(status_code=404, detail="Change record not found")
    resolve_practice_scope(current_user, ch.practice_id)
    ch.approval_status = approval_status
    db.commit()
    return ch


@router.get("/tools/meetings")
def list_meetings(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(MeetingReminder)
    if pid is not None:
        q = q.filter(MeetingReminder.practice_id == pid)
    return q.order_by(MeetingReminder.meeting_at.asc()).all()


@router.post("/tools/meetings", status_code=status.HTTP_201_CREATED)
def create_meeting(payload: MeetingCreate, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user, payload.practice_id)
    if payload.client_id is not None:
        client = db.query(Client).filter(Client.id == payload.client_id).first()
        if not client or (pid is not None and client.practice_id != pid):
            raise HTTPException(status_code=404, detail="Client not found")
        pid = client.practice_id
    if pid is None:
        first_p = db.query(Practice).first()
        pid = first_p.id if first_p else 1
    m = MeetingReminder(practice_id=pid, client_id=payload.client_id, title=payload.title, meeting_at=payload.meeting_at, phone_number=payload.phone_number, sms_status="scheduled")
    db.add(m)
    db.commit()
    db.refresh(m)
    return m


@router.patch("/tools/meetings/{meeting_id}")
def update_meeting(meeting_id: int, payload: MeetingCreate, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    m = db.query(MeetingReminder).filter(MeetingReminder.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Meeting not found")
    resolve_practice_scope(current_user, m.practice_id)
    if payload.client_id is not None and not db.query(Client).filter(Client.id == payload.client_id, Client.practice_id == m.practice_id).first():
        raise HTTPException(status_code=404, detail="Client not found")
    for key in ("client_id", "title", "meeting_at", "phone_number"):
        setattr(m, key, getattr(payload, key))
    db.commit()
    db.refresh(m)
    return m


@router.delete("/tools/meetings/{meeting_id}")
def delete_meeting(meeting_id: int, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    m = db.query(MeetingReminder).filter(MeetingReminder.id == meeting_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Meeting not found")
    resolve_practice_scope(current_user, m.practice_id)
    db.delete(m)
    db.commit()
    return {"status": "deleted", "id": meeting_id}


@router.get("/tools/custom-fields")
def list_custom_fields(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(CustomField)
    if pid is not None:
        q = q.filter(CustomField.practice_id == pid)
    return q.all()


@router.post("/tools/custom-fields", status_code=status.HTTP_201_CREATED)
def create_custom_field(field_label: str, entity_type: str = "client", field_type: str = "text", current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    if pid is None:
        first_p = db.query(Practice).first()
        pid = first_p.id if first_p else 1
    cf = CustomField(practice_id=pid, entity_type=entity_type, field_label=field_label.strip(), field_type=field_type)
    db.add(cf)
    db.commit()
    db.refresh(cf)
    return cf


# --- Email Manager, Outgoing Queue, Templates & Notifications ---
@router.get("/emails/templates")
def list_email_templates(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    q = db.query(EmailTemplate)
    if current_user.role != "admin":
        pid = resolve_practice_scope(current_user)
        q = q.filter((EmailTemplate.practice_id == pid) | (EmailTemplate.practice_id.is_(None)))
    return q.order_by(EmailTemplate.id.desc()).all()


@router.post("/emails/templates", status_code=status.HTTP_201_CREATED)
def create_email_template(name: str, subject: str, body_html: str, category: str = "latest_action", current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    t = EmailTemplate(practice_id=pid, category=category, name=name, subject=subject, body_html=body_html)
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@router.patch("/emails/templates/{template_id}")
def update_email_template(template_id: int, name: str, subject: str, body_html: str, category: str = "latest_action", current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    t = db.query(EmailTemplate).filter(EmailTemplate.id == template_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Email template not found")
    resolve_practice_scope(current_user, t.practice_id)
    t.name, t.subject, t.body_html, t.category = name.strip(), subject.strip(), body_html, category
    db.commit()
    db.refresh(t)
    return t


@router.delete("/emails/templates/{template_id}")
def delete_email_template(template_id: int, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    t = db.query(EmailTemplate).filter(EmailTemplate.id == template_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Email template not found")
    resolve_practice_scope(current_user, t.practice_id)
    db.delete(t)
    db.commit()
    return {"status": "deleted", "id": template_id}


@router.get("/emails/queue")
def list_outgoing_queue(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(OutgoingEmail)
    if pid is not None:
        q = q.filter(OutgoingEmail.practice_id == pid)
    return q.order_by(OutgoingEmail.id.desc()).all()


@router.post("/emails/send", status_code=status.HTTP_201_CREATED)
def queue_or_send_email(payload: EmailSendRequest, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user, payload.practice_id)
    if pid is None:
        first_p = db.query(Practice).first()
        pid = first_p.id if first_p else 1
    recipient = payload.recipient_email.lower().strip()
    subject = payload.subject.strip()
    final_status = payload.queue_status
    if payload.queue_status != "paused":
        sent, err = send_smtp_email(db, practice_id=pid, to_email=recipient, subject=subject, body=payload.body)
        if err:
            raise HTTPException(status_code=502, detail=f"SMTP send failed: {err}")
        if sent:
            final_status = "sent"
    e = OutgoingEmail(
        practice_id=pid,
        client_id=payload.client_id,
        recipient_email=recipient,
        subject=subject,
        body=payload.body,
        queue_status=final_status,
    )
    db.add(e)
    db.commit()
    db.refresh(e)
    return e


@router.patch("/emails/queue/{email_id}/dispatch")
def dispatch_queued_email(email_id: int, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    e = db.query(OutgoingEmail).filter(OutgoingEmail.id == email_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="Email not found")
    sent, err = send_smtp_email(db, practice_id=e.practice_id, to_email=e.recipient_email, subject=e.subject, body=e.body)
    if err:
        raise HTTPException(status_code=502, detail=f"SMTP send failed: {err}")
    e.queue_status = "sent" if sent else "logged_only"
    db.commit()
    db.refresh(e)
    return e


@router.patch("/emails/queue/{email_id}/status")
def update_email_queue_status(email_id: int, queue_status: str, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    if queue_status not in {"queued", "paused", "sent", "logged_only"}:
        raise HTTPException(status_code=400, detail="Invalid queue status")
    e = db.query(OutgoingEmail).filter(OutgoingEmail.id == email_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="Email not found")
    resolve_practice_scope(current_user, e.practice_id)
    e.queue_status = queue_status
    db.commit()
    db.refresh(e)
    return e


@router.delete("/emails/queue/{email_id}")
def delete_queued_email(email_id: int, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    e = db.query(OutgoingEmail).filter(OutgoingEmail.id == email_id).first()
    if not e:
        raise HTTPException(status_code=404, detail="Email not found")
    resolve_practice_scope(current_user, e.practice_id)
    db.delete(e)
    db.commit()
    return {"status": "deleted", "id": email_id}


@router.get("/notifications")
def list_notifications(category: Optional[str] = Query(None), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Notification).filter(Notification.user_id == current_user.id)
    if category == "archived":
        q = q.filter(Notification.is_archived == True)  # noqa: E712
    elif category:
        q = q.filter(Notification.category == category, Notification.is_archived == False)  # noqa: E712
    return q.order_by(Notification.id.desc()).all()


@router.patch("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_read = True
    db.commit()
    return n


@router.patch("/notifications/{notif_id}/archive")
def archive_notification(notif_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found")
    n.is_archived = True
    db.commit()
    return n


@router.post("/notifications", status_code=status.HTTP_201_CREATED)
def create_notification(user_id: int, title: str, message: str, category: str = "general", current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    if current_user.role != "admin":
        resolve_practice_scope(current_user, target.practice_id)
    n = Notification(practice_id=target.practice_id, user_id=target.id, title=title.strip(), message=message.strip(), category=category)
    db.add(n)
    db.commit()
    db.refresh(n)
    return n


# --- Admin, Practices, Users, Integrations, Automation & Demo Seed ---
@router.get("/practices", response_model=list[dict])
def list_practices(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Practice)
    if current_user.role != "admin":
        q = q.filter(Practice.id == current_user.practice_id)
    return [{"id": p.id, "name": p.name, "code": p.code, "email": p.email, "status": p.status, "is_demo": p.is_demo} for p in q.all()]


@router.post("/practices", response_model=PracticeOut, status_code=status.HTTP_201_CREATED)
def create_practice(payload: PracticeCreate, current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    if db.query(Practice).filter(Practice.code == payload.code.strip().upper()).first():
        raise HTTPException(status_code=400, detail="Practice code exists")
    p = Practice(name=payload.name.strip(), code=payload.code.strip().upper(), email=payload.email.lower().strip(), phone=payload.phone, address=payload.address, company_reg_no=payload.company_reg_no)
    db.add(p)
    db.commit()
    db.refresh(p)
    record_audit(db, user=current_user, action="CREATE_PRACTICE", entity_type="practice", entity_id=str(p.id), practice_id=p.id)
    return p


@router.get("/users")
def list_users(current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(User)
    if pid is not None:
        q = q.filter(User.practice_id == pid)
    return q.order_by(User.id.desc()).all()


@router.post("/users", status_code=status.HTTP_201_CREATED)
def create_user(payload: UserCreate, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    if current_user.role != "admin" and payload.role == "admin":
        raise HTTPException(status_code=403, detail="Only admin can create admin users")
    pid = resolve_practice_scope(current_user, payload.practice_id) if payload.role != "admin" else None
    if db.query(User).filter(User.email == payload.email.lower().strip()).first():
        raise HTTPException(status_code=400, detail="Email already exists")
    u = User(practice_id=pid, email=payload.email.lower().strip(), first_name=payload.first_name.strip(), last_name=payload.last_name.strip(), password_hash=hash_password(payload.password), role=payload.role, status="active")
    db.add(u)
    db.commit()
    db.refresh(u)
    return u


@router.get("/integrations")
def list_integrations(current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(IntegrationSetting)
    if pid is not None:
        q = q.filter((IntegrationSetting.practice_id == pid) | (IntegrationSetting.practice_id == None))  # noqa: E711
    return q.all()


@router.post("/integrations")
def upsert_integration(provider: str, display_name: str, is_enabled: bool = False, config_json: str = "{}", current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    item = db.query(IntegrationSetting).filter(IntegrationSetting.practice_id == pid, IntegrationSetting.provider == provider).first()
    if item:
        item.display_name, item.is_enabled, item.config_json = display_name, is_enabled, config_json
        item.status = "connected" if is_enabled else "not_configured"
    else:
        item = IntegrationSetting(practice_id=pid, provider=provider, display_name=display_name, is_enabled=is_enabled, config_json=config_json, status="connected" if is_enabled else "not_configured")
        db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/automation")
def list_automation(current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(AutomationSetting)
    if pid is not None:
        q = q.filter(AutomationSetting.practice_id == pid)
    return q.all()


@router.patch("/automation/{rule_id}")
def toggle_automation(rule_id: int, is_enabled: bool, days_before: Optional[int] = None, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    q = db.query(AutomationSetting).filter(AutomationSetting.id == rule_id)
    if current_user.role != "admin":
        q = q.filter(AutomationSetting.practice_id == resolve_practice_scope(current_user))
    r = q.first()
    if not r:
        raise HTTPException(status_code=404, detail="Automation rule not found")
    if days_before is not None and not 0 <= days_before <= 3650:
        raise HTTPException(status_code=422, detail="Reminder lead time must be between 0 and 3650 days")
    r.is_enabled = is_enabled
    if days_before is not None:
        r.days_before = days_before
    db.commit()
    return r


@router.post("/automation/run")
def execute_local_automation(current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    if current_user.role == "admin":
        return run_local_automation(db)
    return run_local_automation(db, practice_id=resolve_practice_scope(current_user), all_practices=False)


@router.get("/automation/executions")
def list_automation_executions(current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    q = db.query(AutomationExecution)
    if current_user.role != "admin":
        q = q.filter(AutomationExecution.practice_id == resolve_practice_scope(current_user))
    return q.order_by(AutomationExecution.id.desc()).limit(250).all()


@router.get("/audit-logs")
def list_audits(current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    q = db.query(AuditLog)
    if current_user.role != "admin":
        q = q.filter(AuditLog.practice_id == current_user.practice_id)
    return q.order_by(AuditLog.id.desc()).limit(50).all()


@router.post("/admin/demo-seed")
def trigger_demo_seed(current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    return seed_demo_data(db)


@router.delete("/admin/demo-seed")
def remove_demo_seed(current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    return clear_demo_data(db)


DEFAULT_MODULES = ["clients", "workflows", "tasks", "documents", "xero", "hmrc", "timelog", "reports", "emails"]


@router.get("/permissions/{user_id}")
def get_user_permissions(user_id: int, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    if current_user.role != "admin":
        resolve_practice_scope(current_user, u.practice_id)
    existing = {p.module_key: p for p in db.query(StaffPermission).filter(StaffPermission.user_id == user_id).all()}
    return [
        {
            "module_key": m,
            "can_view": existing[m].can_view if m in existing else True,
            "can_edit": existing[m].can_edit if m in existing else True,
            "can_delete": existing[m].can_delete if m in existing else False,
        }
        for m in DEFAULT_MODULES
    ]


@router.put("/permissions/{user_id}")
def save_user_permissions(user_id: int, items: list[dict], current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == user_id).first()
    if not u:
        raise HTTPException(status_code=404, detail="User not found")
    if current_user.role != "admin":
        resolve_practice_scope(current_user, u.practice_id)
    db.query(StaffPermission).filter(StaffPermission.user_id == user_id).delete(synchronize_session=False)
    for it in items:
        db.add(
            StaffPermission(
                practice_id=u.practice_id,
                user_id=user_id,
                module_key=it["module_key"],
                can_view=bool(it.get("can_view", True)),
                can_edit=bool(it.get("can_edit", True)),
                can_delete=bool(it.get("can_delete", False)),
            )
        )
    db.commit()
    return {"status": "saved", "user_id": user_id}


@router.post("/admin/import-legacy-sql")
def trigger_legacy_sql_import(current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    return import_legacy_laravel_sql(db)
