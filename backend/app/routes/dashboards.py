from fastapi import APIRouter, Body, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_client_for_portal_user, get_staff_for_user, require_roles, resolve_practice_scope
from app.models.crm_models import (
    AuditLog,
    ChApproveChange,
    Client,
    HmrcDeadline,
    LoeDocument,
    OutgoingEmail,
    Practice,
    StaffDetail,
    Task,
    TimeLog,
    User,
    Workflow,
    XeroInvoice,
)

router = APIRouter(prefix="/dashboards", tags=["Dashboards"])


@router.get("/admin")
def admin_dashboard(current_user: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    practices = db.query(Practice).all()
    users = db.query(User).all()
    clients = db.query(Client).all()
    invoices = db.query(XeroInvoice).all()
    audits = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(10).all()

    return {
        "kpis": {
            "total_practices": len(practices),
            "active_practices": sum(1 for p in practices if p.status == "active"),
            "total_users": len(users),
            "total_clients": len(clients),
            "total_invoiced_gbp": round(sum(i.total_amount for i in invoices if i.status != "VOIDED"), 2),
        },
        "demo_mode_active": any(p.is_demo for p in practices) or any(c.is_demo for c in clients),
        "practices": [
            {
                "id": p.id,
                "name": p.name,
                "code": p.code,
                "email": p.email,
                "status": p.status,
                "is_demo": p.is_demo,
                "client_count": sum(1 for c in clients if c.practice_id == p.id),
            }
            for p in practices
        ],
        "recent_audits": [
            {"id": a.id, "action": a.action, "entity_type": a.entity_type, "entity_id": a.entity_id, "created_at": a.created_at.isoformat()}
            for a in audits
        ],
    }


@router.get("/practice")
def practice_dashboard(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    cq = db.query(Client)
    tq = db.query(Task)
    hq = db.query(HmrcDeadline)
    iq = db.query(XeroInvoice)
    dq = db.query(LoeDocument)
    oq = db.query(OutgoingEmail)
    chq = db.query(ChApproveChange)
    tlq = db.query(TimeLog)

    if pid is not None:
        cq = cq.filter(Client.practice_id == pid)
        tq = tq.filter(Task.practice_id == pid)
        hq = hq.filter(HmrcDeadline.practice_id == pid)
        iq = iq.filter(XeroInvoice.practice_id == pid)
        dq = dq.filter(LoeDocument.practice_id == pid)
        oq = oq.filter(OutgoingEmail.practice_id == pid)
        chq = chq.filter(ChApproveChange.practice_id == pid)
        tlq = tlq.filter(TimeLog.practice_id == pid)

    clients = cq.all()
    tasks = tq.all()
    hmrc = hq.all()
    invoices = iq.all()
    docs = dq.all()
    emails = oq.all()
    ch_changes = chq.all()
    timelogs = tlq.all()

    task_by_status = {}
    for t in tasks:
        task_by_status[t.task_status_label] = task_by_status.get(t.task_status_label, 0) + 1

    return {
        "kpis": {
            "active_clients": sum(1 for c in clients if c.status == "active"),
            "prospects": sum(1 for c in clients if c.status == "prospect"),
            "missing_data_clients": sum(1 for c in clients if c.status == "missing_data" or bool(c.missing_data_notes)),
            "unsigned_loes": sum(1 for d in docs if d.doc_type == "loe" and not d.is_signed),
            "pending_ch_approvals": sum(1 for ch in ch_changes if ch.approval_status == "pending"),
            "queued_emails": sum(1 for e in emails if e.queue_status == "queued"),
            "total_tasks": len(tasks),
            "billable_hours": round(sum(tl.hours for tl in timelogs if tl.billable), 1),
            "xero_outstanding_gbp": round(sum((i.total_amount - i.paid_amount) for i in invoices if i.status not in ("PAID", "VOIDED")), 2),
        },
        "task_by_status": task_by_status,
        "upcoming_hmrc": [
            {"id": h.id, "tax_type": h.tax_type, "reference_code": h.reference_code, "due_date": h.due_date.isoformat(), "filing_status": h.filing_status, "amount_due": h.amount_due}
            for h in sorted(hmrc, key=lambda x: x.due_date)[:6]
        ],
        "urgent_clients": [
            {"id": c.id, "company_name": c.company_name, "urgent_notes": c.urgent_notes}
            for c in clients if c.urgent_notes
        ][:5],
    }


@router.get("/staff")
def staff_dashboard(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    staff = get_staff_for_user(db, current_user)
    tq = db.query(Task)
    tlq = db.query(TimeLog)
    if pid is not None:
        tq = tq.filter(Task.practice_id == pid)
        tlq = tlq.filter(TimeLog.practice_id == pid)
    if staff:
        tq = tq.filter(Task.assigned_staff_id == staff.id)
        tlq = tlq.filter(TimeLog.staff_id == staff.id)
    tasks = tq.all()
    logs = tlq.all()
    return {
        "staff": {"id": staff.id, "full_name": staff.full_name, "job_title": staff.job_title, "department": staff.department} if staff else None,
        "kpis": {
            "assigned_tasks": len(tasks),
            "recurring_tasks": sum(1 for t in tasks if t.is_recurring),
            "logged_hours": round(sum(l.hours for l in logs), 1),
        },
        "tasks": [
            {"id": t.id, "title": t.title, "task_status_label": t.task_status_label, "priority": t.priority, "due_date": t.due_date.isoformat() if t.due_date else None}
            for t in tasks
        ],
    }


@router.get("/client-portal")
def client_portal_dashboard(current_user: User = Depends(require_roles("client", "admin", "practice")), db: Session = Depends(get_db)):
    client = get_client_for_portal_user(db, current_user)
    if current_user.role == "client" and not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No client profile linked")

    if client:
        deadlines = db.query(HmrcDeadline).filter(HmrcDeadline.client_id == client.id).all()
        docs = db.query(LoeDocument).filter(LoeDocument.client_id == client.id, LoeDocument.is_portal_visible == True).all()  # noqa: E712
        invoices = db.query(XeroInvoice).filter(XeroInvoice.client_id == client.id).all()
        workflows = db.query(Workflow).filter(Workflow.client_id == client.id).all()
    else:
        deadlines = db.query(HmrcDeadline).limit(10).all()
        docs = db.query(LoeDocument).filter(LoeDocument.is_portal_visible == True).limit(10).all()  # noqa: E712
        invoices = db.query(XeroInvoice).limit(10).all()
        workflows = db.query(Workflow).limit(10).all()

    return {
        "client": {
            "id": client.id,
            "company_name": client.company_name,
            "contact_name": client.contact_name,
            "client_type": client.client_type,
            "company_number": client.company_number,
            "utr_number": client.utr_number,
            "vat_number": client.vat_number,
            "email": client.email,
            "phone": client.phone,
        }
        if client
        else None,
        "kpis": {
            "upcoming_deadlines": len(deadlines),
            "shared_documents": len(docs),
            "tax_liabilities_gbp": round(sum(d.amount_due for d in deadlines if d.filing_status != "filed"), 2),
            "invoices_due_gbp": round(sum((i.total_amount - i.paid_amount) for i in invoices if i.status not in ("PAID", "VOIDED")), 2),
        },
        "deadlines": [{"id": d.id, "tax_type": d.tax_type, "due_date": d.due_date.isoformat(), "amount_due": d.amount_due, "filing_status": d.filing_status} for d in deadlines],
        "documents": [{"id": d.id, "title": d.title, "doc_type": d.doc_type, "is_signed": d.is_signed, "file_name": d.file_name} for d in docs],
        "invoices": [{"id": i.id, "invoice_number": i.invoice_number, "total_amount": i.total_amount, "paid_amount": i.paid_amount, "currency": i.currency, "status": i.status, "due_date": i.due_date.isoformat()} for i in invoices],
        "workflows": [{"id": w.id, "name": w.name, "service_name": w.service_name, "progress_pct": w.progress_pct, "status": w.status} for w in workflows],
    }


@router.patch("/client-portal/company-details")
def update_client_portal_company_details(
    payload: dict = Body(...),
    current_user: User = Depends(require_roles("client")),
    db: Session = Depends(get_db),
):
    """Allow a portal user to keep the core company/contact details current.

    The legacy Laravel portal exposed this as ``update_companyDetail``.  The
    migrated schema stores the core fields directly on Client, so only those
    fields are accepted here; practice-only or external integration fields
    cannot be changed by a client user.
    """
    client = get_client_for_portal_user(db, current_user)
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No client profile linked")

    allowed = {"company_name", "contact_name", "email", "phone", "company_number", "utr_number", "vat_number"}
    unknown = set(payload) - allowed
    if unknown:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"Unsupported company detail fields: {', '.join(sorted(unknown))}")

    for field in allowed & set(payload):
        value = payload[field]
        if value is not None and not isinstance(value, str):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"{field} must be text or null")
        if field in {"company_name", "contact_name", "email"} and not (value or "").strip():
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=f"{field} cannot be blank")
        setattr(client, field, value.strip() if isinstance(value, str) else value)

    db.commit()
    db.refresh(client)
    return {
        "message": "Company details updated",
        "client": {
            "id": client.id,
            "company_name": client.company_name,
            "contact_name": client.contact_name,
            "email": client.email,
            "phone": client.phone,
            "company_number": client.company_number,
            "utr_number": client.utr_number,
            "vat_number": client.vat_number,
        },
    }
