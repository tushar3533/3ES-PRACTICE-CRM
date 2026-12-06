from datetime import datetime, timezone
import os
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import record_audit, require_roles, resolve_practice_scope
from app.models.crm_models import Client, ClientContact, ClientSectionRecord, ClientTimelineEvent, LoeWorkflow, MailboxAttachment, MailboxCc, MailboxMessage, User

router = APIRouter(tags=["Laravel parity modules"])

CLIENT_SECTIONS = {
    "client_internal", "company_details", "income_details", "previous_accountant",
    "other_details", "service_required", "client_registration", "account_and_return",
    "confirmation_statement", "vat_details", "paye_details", "staff_tasks",
    "staff_tasks_monitor", "agent_authorization", "management_account", "cis",
    "custom_fields", "missing_data", "charity_account_and_return", "ct600_return",
    "business_details", "charity_details", "custom_service_data", "custom_service_tasks",
}
CLIENT_PORTAL_SECTIONS = {"company_details", "client_registration", "vat_details", "paye_details", "account_and_return"}


def _section_out(record: ClientSectionRecord) -> dict:
    return {column.name: getattr(record, column.name) for column in ClientSectionRecord.__table__.columns}


class ContactPayload(BaseModel):
    full_name: str = Field(min_length=2, max_length=200)
    role: str = "Primary contact"
    email: Optional[str] = None
    phone: Optional[str] = None
    is_primary: bool = False
    notes: Optional[str] = None


class TimelinePayload(BaseModel):
    event_type: str = "note"
    title: str = Field(min_length=2, max_length=200)
    body: str = Field(min_length=1)


class LoePayload(BaseModel):
    client_id: int
    title: str = Field(min_length=2, max_length=255)
    service_name: str = Field(min_length=2, max_length=150)
    status: str = "draft"
    fee: float = Field(default=0, ge=0)
    notes: Optional[str] = None


class MailboxPayload(BaseModel):
    client_id: Optional[int] = None
    thread_key: Optional[str] = None
    direction: str = "outbound"
    from_email: str
    to_email: str
    subject: str = Field(min_length=1, max_length=255)
    body: str = Field(min_length=1)
    status: str = "queued"
    cc: list[str] = Field(default_factory=list)


class MailboxReplyPayload(BaseModel):
    to_email: str = Field(min_length=5, max_length=200)
    subject: str = Field(min_length=1, max_length=255)
    body: str = Field(min_length=1)
    cc: list[str] = Field(default_factory=list)


class MailboxUpdatePayload(BaseModel):
    folder: Optional[str] = Field(default=None, pattern="^(inbox|sent|drafts|trash|archive)$")
    is_read: Optional[bool] = None


def _client(db: Session, client_id: int, user: User) -> Client:
    query = db.query(Client).filter(Client.id == client_id)
    if user.role == "client":
        query = query.filter(Client.portal_user_id == user.id)
    elif user.role != "admin":
        query = query.filter(Client.practice_id == resolve_practice_scope(user))
    elif user.practice_id is not None:
        query = query.filter(Client.practice_id == user.practice_id)
    client = query.first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


class ClientSectionPayload(BaseModel):
    data: dict[str, object]
    status: str = Field(default="draft", pattern="^(draft|in_progress|complete|needs_review)$")


@router.get("/clients/{client_id}/sections")
def list_client_sections(client_id: int, current_user: User = Depends(require_roles("admin", "practice", "staff", "client")), db: Session = Depends(get_db)):
    client = _client(db, client_id, current_user)
    q = db.query(ClientSectionRecord).filter(ClientSectionRecord.client_id == client.id)
    if current_user.role == "client":
        q = q.filter(ClientSectionRecord.section_key.in_(CLIENT_PORTAL_SECTIONS))
    return [_section_out(record) for record in q.order_by(ClientSectionRecord.section_key).all()]


@router.put("/clients/{client_id}/sections/{section_key}")
def save_client_section(client_id: int, section_key: str, payload: ClientSectionPayload, current_user: User = Depends(require_roles("admin", "practice", "staff", "client")), db: Session = Depends(get_db)):
    if section_key not in CLIENT_SECTIONS:
        raise HTTPException(status_code=404, detail="Unknown client dossier section")
    if current_user.role == "client" and section_key not in CLIENT_PORTAL_SECTIONS:
        raise HTTPException(status_code=403, detail="This section is managed by the practice")
    if len(payload.data) > 150:
        raise HTTPException(status_code=422, detail="A section may contain at most 150 fields")
    if any(len(str(key)) > 120 for key in payload.data):
        raise HTTPException(status_code=422, detail="Field names may not exceed 120 characters")
    client = _client(db, client_id, current_user)
    record = db.query(ClientSectionRecord).filter_by(client_id=client.id, section_key=section_key).first()
    if record is None:
        record = ClientSectionRecord(practice_id=client.practice_id, client_id=client.id, section_key=section_key)
        db.add(record)
    record.data = payload.data
    record.status = payload.status
    record.updated_by = current_user.id
    db.commit()
    db.refresh(record)
    record_audit(db, user=current_user, action="SAVE_CLIENT_SECTION", entity_type=section_key, entity_id=record.id, practice_id=client.practice_id)
    return _section_out(record)


@router.delete("/clients/{client_id}/sections/{section_key}")
def delete_client_section(client_id: int, section_key: str, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    if section_key not in CLIENT_SECTIONS:
        raise HTTPException(status_code=404, detail="Unknown client dossier section")
    client = _client(db, client_id, current_user)
    record = db.query(ClientSectionRecord).filter_by(client_id=client.id, section_key=section_key).first()
    if record:
        db.delete(record)
        db.commit()
    record_audit(db, user=current_user, action="DELETE_CLIENT_SECTION", entity_type=section_key, entity_id=client.id, practice_id=client.practice_id)
    return {"deleted": bool(record)}


@router.get("/clients/{client_id}/contacts")
def list_contacts(client_id: int, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    client = _client(db, client_id, current_user)
    return db.query(ClientContact).filter(ClientContact.client_id == client.id).order_by(ClientContact.is_primary.desc(), ClientContact.full_name).all()


@router.post("/clients/{client_id}/contacts", status_code=status.HTTP_201_CREATED)
def create_contact(client_id: int, payload: ContactPayload, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    client = _client(db, client_id, current_user)
    if payload.is_primary:
        db.query(ClientContact).filter(ClientContact.client_id == client.id).update({ClientContact.is_primary: False})
    contact = ClientContact(practice_id=client.practice_id, client_id=client.id, **payload.model_dump())
    db.add(contact)
    db.commit()
    db.refresh(contact)
    return contact


@router.patch("/contacts/{contact_id}")
def update_contact(contact_id: int, payload: ContactPayload, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    query = db.query(ClientContact).filter(ClientContact.id == contact_id)
    if current_user.practice_id is not None:
        query = query.filter(ClientContact.practice_id == current_user.practice_id)
    contact = query.first()
    if not contact:
        raise HTTPException(status_code=404, detail="Contact not found")
    if payload.is_primary:
        db.query(ClientContact).filter(ClientContact.client_id == contact.client_id).update({ClientContact.is_primary: False})
    for key, value in payload.model_dump().items():
        setattr(contact, key, value)
    db.commit()
    db.refresh(contact)
    return contact


@router.get("/clients/{client_id}/timeline")
def list_timeline(client_id: int, current_user: User = Depends(require_roles("admin", "practice", "staff", "client")), db: Session = Depends(get_db)):
    client = _client(db, client_id, current_user)
    return db.query(ClientTimelineEvent).filter(ClientTimelineEvent.client_id == client.id).order_by(ClientTimelineEvent.created_at.desc()).all()


@router.post("/clients/{client_id}/timeline", status_code=status.HTTP_201_CREATED)
def add_timeline_event(client_id: int, payload: TimelinePayload, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    client = _client(db, client_id, current_user)
    event = ClientTimelineEvent(practice_id=client.practice_id, client_id=client.id, created_by=current_user.email, **payload.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("/loe-workflows")
def list_loe(current_user: User = Depends(require_roles("admin", "practice", "staff", "client")), db: Session = Depends(get_db)):
    query = db.query(LoeWorkflow)
    if current_user.practice_id is not None:
        query = query.filter(LoeWorkflow.practice_id == current_user.practice_id)
    if current_user.role == "client":
        query = query.join(Client, Client.id == LoeWorkflow.client_id).filter(Client.portal_user_id == current_user.id)
    return query.order_by(LoeWorkflow.created_at.desc()).all()


@router.post("/loe-workflows", status_code=status.HTTP_201_CREATED)
def create_loe(payload: LoePayload, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    client = _client(db, payload.client_id, current_user)
    loe = LoeWorkflow(practice_id=client.practice_id, **payload.model_dump())
    db.add(loe)
    db.commit()
    db.refresh(loe)
    return loe


@router.patch("/loe-workflows/{loe_id}/status")
def update_loe_status(loe_id: int, status_value: str, current_user: User = Depends(require_roles("admin", "practice", "staff", "client")), db: Session = Depends(get_db)):
    query = db.query(LoeWorkflow).filter(LoeWorkflow.id == loe_id)
    if current_user.practice_id is not None:
        query = query.filter(LoeWorkflow.practice_id == current_user.practice_id)
    loe = query.first()
    if not loe:
        raise HTTPException(status_code=404, detail="LOE workflow not found")
    if current_user.role == "client" and _client(db, loe.client_id, current_user).portal_user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not allowed")
    loe.status = status_value
    if status_value == "sent" and not loe.sent_at:
        loe.sent_at = datetime.now(timezone.utc)
    if status_value == "signed":
        loe.signed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(loe)
    return loe


@router.get("/mailbox/messages")
def list_mailbox(folder: Optional[str] = None, search: Optional[str] = None, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    query = db.query(MailboxMessage)
    if current_user.role != "admin":
        query = query.filter(MailboxMessage.practice_id == resolve_practice_scope(current_user))
    if folder:
        if folder not in {"inbox", "sent", "drafts", "trash", "archive"}:
            raise HTTPException(status_code=422, detail="Invalid mailbox folder")
        query = query.filter(MailboxMessage.folder == folder)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter((MailboxMessage.subject.ilike(term)) | (MailboxMessage.from_email.ilike(term)) | (MailboxMessage.to_email.ilike(term)))
    return [_mailbox_out(db, item) for item in query.order_by(MailboxMessage.created_at.desc()).limit(200).all()]


@router.post("/mailbox/messages", status_code=status.HTTP_201_CREATED)
def create_mailbox_message(payload: MailboxPayload, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    client = _client(db, payload.client_id, current_user) if payload.client_id else None
    practice_id = client.practice_id if client else current_user.practice_id
    if practice_id is None:
        raise HTTPException(status_code=400, detail="A practice is required for mailbox messages")
    values = payload.model_dump(exclude={"thread_key", "cc"})
    values["folder"] = "drafts" if payload.status == "draft" else ("sent" if payload.direction == "outbound" else "inbox")
    message = MailboxMessage(practice_id=practice_id, thread_key=payload.thread_key or str(uuid4()), **values)
    db.add(message)
    db.commit()
    db.refresh(message)
    for email in payload.cc:
        db.add(MailboxCc(message_id=message.id, email=email.strip().lower()))
    db.commit()
    return _mailbox_out(db, message)


def _mailbox_out(db: Session, message: MailboxMessage) -> dict:
    return {
        "id": message.id, "practice_id": message.practice_id, "client_id": message.client_id,
        "thread_key": message.thread_key, "direction": message.direction, "from_email": message.from_email,
        "to_email": message.to_email, "subject": message.subject, "body": message.body,
        "status": message.status, "folder": message.folder, "is_read": message.is_read,
        "in_reply_to_id": message.in_reply_to_id, "created_at": message.created_at,
        "cc": [x.email for x in db.query(MailboxCc).filter_by(message_id=message.id).all()],
        "attachments": [{"id": x.id, "file_name": x.file_name, "file_size": x.file_size} for x in db.query(MailboxAttachment).filter_by(message_id=message.id).all()],
    }


def _mailbox_access(db: Session, message_id: int, user: User) -> MailboxMessage:
    query = db.query(MailboxMessage).filter(MailboxMessage.id == message_id)
    if user.role != "admin":
        query = query.filter(MailboxMessage.practice_id == resolve_practice_scope(user))
    message = query.first()
    if not message:
        raise HTTPException(status_code=404, detail="Mailbox message not found")
    return message


@router.get("/mailbox/messages/{message_id}")
def get_mailbox_message(message_id: int, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    message = _mailbox_access(db, message_id, current_user)
    message.is_read = True
    db.commit()
    return _mailbox_out(db, message)


@router.patch("/mailbox/messages/{message_id}")
def update_mailbox_message(message_id: int, payload: MailboxUpdatePayload, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    message = _mailbox_access(db, message_id, current_user)
    if payload.folder is not None:
        message.folder = payload.folder
    if payload.is_read is not None:
        message.is_read = payload.is_read
    db.commit()
    return _mailbox_out(db, message)


@router.post("/mailbox/messages/{message_id}/reply", status_code=status.HTTP_201_CREATED)
def reply_to_mailbox_message(message_id: int, payload: MailboxReplyPayload, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    parent = _mailbox_access(db, message_id, current_user)
    reply = MailboxMessage(practice_id=parent.practice_id, client_id=parent.client_id, thread_key=parent.thread_key, direction="outbound", from_email=current_user.email, to_email=payload.to_email.strip().lower(), subject=payload.subject, body=payload.body, status="draft", folder="drafts", in_reply_to_id=parent.id)
    db.add(reply)
    db.flush()
    db.add_all([MailboxCc(message_id=reply.id, email=email.strip().lower()) for email in payload.cc])
    db.commit()
    db.refresh(reply)
    return _mailbox_out(db, reply)


@router.post("/mailbox/messages/{message_id}/forward", status_code=status.HTTP_201_CREATED)
def forward_mailbox_message(message_id: int, payload: MailboxReplyPayload, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    parent = _mailbox_access(db, message_id, current_user)
    forwarded = MailboxMessage(practice_id=parent.practice_id, client_id=parent.client_id, thread_key=str(uuid4()), direction="outbound", from_email=current_user.email, to_email=payload.to_email.strip().lower(), subject=payload.subject, body=payload.body, status="draft", folder="drafts", in_reply_to_id=parent.id)
    db.add(forwarded)
    db.flush()
    db.add_all([MailboxCc(message_id=forwarded.id, email=email.strip().lower()) for email in payload.cc])
    db.commit()
    db.refresh(forwarded)
    return _mailbox_out(db, forwarded)


@router.post("/mailbox/messages/{message_id}/attachments", status_code=status.HTTP_201_CREATED)
async def upload_mailbox_attachment(message_id: int, file: UploadFile = File(...), current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    message = _mailbox_access(db, message_id, current_user)
    content = await file.read(25 * 1024 * 1024 + 1)
    if len(content) > 25 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Attachments are limited to 25 MB")
    original_name = os.path.basename(file.filename or "attachment")[:255]
    folder = os.path.abspath(os.path.join(settings.UPLOAD_DIR, "mailbox", str(message.practice_id)))
    os.makedirs(folder, exist_ok=True)
    path = os.path.abspath(os.path.join(folder, f"{uuid4().hex}_{original_name}"))
    if os.path.commonpath([folder, path]) != folder:
        raise HTTPException(status_code=400, detail="Invalid file name")
    with open(path, "wb") as stream:
        stream.write(content)
    attachment = MailboxAttachment(message_id=message.id, file_name=original_name, storage_path=path, content_type=file.content_type, file_size=len(content))
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return {"id": attachment.id, "file_name": attachment.file_name, "file_size": attachment.file_size}


@router.get("/mailbox/attachments/{attachment_id}/download")
def download_mailbox_attachment(attachment_id: int, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    attachment = db.query(MailboxAttachment).filter(MailboxAttachment.id == attachment_id).first()
    if not attachment:
        raise HTTPException(status_code=404, detail="Attachment not found")
    message = _mailbox_access(db, attachment.message_id, current_user)
    folder = os.path.abspath(os.path.join(settings.UPLOAD_DIR, "mailbox", str(message.practice_id)))
    path = os.path.abspath(attachment.storage_path)
    if os.path.commonpath([folder, path]) != folder or not os.path.isfile(path):
        raise HTTPException(status_code=404, detail="Attachment file not found")
    return FileResponse(path, filename=attachment.file_name, media_type=attachment.content_type or "application/octet-stream")
