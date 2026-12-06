import csv
import io
from typing import Optional
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import record_audit, require_roles, resolve_practice_scope
from app.core.security import hash_password
from app.models.crm_models import Client, HmrcDeadline, LoeDocument, Practice, StaffDetail, Task, User, Workflow, XeroInvoice
from app.schemas.crm_schemas import ClientCreate, ClientOut, ClientUpdate

router = APIRouter(prefix="/clients", tags=["Clients"])


def _client_out(c: Client) -> ClientOut:
    return ClientOut.model_validate(c) if hasattr(ClientOut, "model_validate") else ClientOut.from_orm(c)


@router.get("")
def list_clients(
    search: Optional[str] = Query(None),
    view_mode: Optional[str] = Query(None),  # all, prospects, portal, missing_data, urgent_notes, archived
    client_type: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    current_user: User = Depends(require_roles("admin", "practice", "staff")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user)
    q = db.query(Client)
    if pid is not None:
        q = q.filter(Client.practice_id == pid)

    if view_mode == "prospects":
        q = q.filter(Client.status == "prospect")
    elif view_mode == "portal":
        q = q.filter(Client.is_portal_registered == True)  # noqa: E712
    elif view_mode == "missing_data":
        q = q.filter((Client.status == "missing_data") | (Client.missing_data_notes != None))  # noqa: E711
    elif view_mode == "urgent_notes":
        q = q.filter(Client.urgent_notes != None)  # noqa: E711
    elif view_mode == "archived":
        q = q.filter(Client.status == "archived")
    else:
        q = q.filter(Client.status != "archived")

    if client_type:
        q = q.filter(Client.client_type == client_type)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            (Client.company_name.ilike(term))
            | (Client.contact_name.ilike(term))
            | (Client.client_code.ilike(term))
            | (Client.email.ilike(term))
        )
    total = q.count()
    items = q.order_by(Client.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"items": [_client_out(i) for i in items], "total": total, "page": page, "page_size": page_size}


@router.get("/{client_id}/summary")
def client_360_summary(
    client_id: int,
    current_user: User = Depends(require_roles("admin", "practice", "staff", "client")),
    db: Session = Depends(get_db),
):
    c = db.query(Client).filter(Client.id == client_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Client not found")
    if current_user.role == "client" and c.portal_user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Client not found")
    resolve_practice_scope(current_user, c.practice_id)
    return {
        "client": _client_out(c),
        "workflows": [{"id": w.id, "name": w.name, "service_name": w.service_name, "progress_pct": w.progress_pct} for w in db.query(Workflow).filter(Workflow.client_id == c.id).all()],
        "tasks": [{"id": t.id, "title": t.title, "task_status_label": t.task_status_label, "priority": t.priority} for t in db.query(Task).filter(Task.client_id == c.id).all()],
        "hmrc": [{"id": h.id, "tax_type": h.tax_type, "due_date": h.due_date.isoformat(), "filing_status": h.filing_status, "amount_due": h.amount_due} for h in db.query(HmrcDeadline).filter(HmrcDeadline.client_id == c.id).all()],
        "invoices": [{"id": i.id, "invoice_number": i.invoice_number, "total_amount": i.total_amount, "paid_amount": i.paid_amount, "currency": i.currency, "status": i.status} for i in db.query(XeroInvoice).filter(XeroInvoice.client_id == c.id).all()],
        "documents": [{"id": d.id, "title": d.title, "doc_type": d.doc_type, "is_signed": d.is_signed} for d in db.query(LoeDocument).filter(LoeDocument.client_id == c.id).all()],
    }


@router.post("", response_model=ClientOut, status_code=status.HTTP_201_CREATED)
def create_client(
    payload: ClientCreate,
    current_user: User = Depends(require_roles("admin", "practice", "staff")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user, payload.practice_id)
    if pid is None:
        first_p = db.query(Practice).first()
        if not first_p:
            raise HTTPException(status_code=400, detail="Create a practice first")
        pid = first_p.id

    if payload.assigned_staff_id is not None:
        if not db.query(StaffDetail).filter(StaffDetail.id == payload.assigned_staff_id, StaffDetail.practice_id == pid).first():
            raise HTTPException(status_code=422, detail="Staff member must belong to the client's practice")

    portal_user_id = None
    if payload.create_portal_user:
        if not payload.portal_password or len(payload.portal_password) < 8:
            raise HTTPException(status_code=400, detail="Portal password (min 8 chars) required")
        if db.query(User).filter(User.email == payload.email.lower().strip()).first():
            raise HTTPException(status_code=400, detail="Email already exists")
        pu = User(
            practice_id=pid,
            email=payload.email.lower().strip(),
            first_name=payload.contact_name.strip(),
            password_hash=hash_password(payload.portal_password),
            role="client",
            status="active",
        )
        db.add(pu)
        db.flush()
        portal_user_id = pu.id

    c = Client(
        practice_id=pid,
        portal_user_id=portal_user_id,
        assigned_staff_id=payload.assigned_staff_id,
        client_code=payload.client_code.strip().upper(),
        company_name=payload.company_name.strip(),
        contact_name=payload.contact_name.strip(),
        email=payload.email.lower().strip(),
        phone=payload.phone,
        client_type=payload.client_type,
        company_number=payload.company_number,
        utr_number=payload.utr_number,
        vat_number=payload.vat_number,
        status=payload.status,
        is_portal_registered=bool(portal_user_id),
        missing_data_notes=payload.missing_data_notes,
        urgent_notes=payload.urgent_notes,
        is_demo=False,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    record_audit(db, user=current_user, action="CREATE_CLIENT", entity_type="client", entity_id=str(c.id), practice_id=pid)
    return c


@router.patch("/{client_id}", response_model=ClientOut)
def update_client(
    client_id: int,
    payload: ClientUpdate,
    current_user: User = Depends(require_roles("admin", "practice", "staff")),
    db: Session = Depends(get_db),
):
    c = db.query(Client).filter(Client.id == client_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Client not found")
    resolve_practice_scope(current_user, c.practice_id)
    for k, v in payload.dict(exclude_unset=True).items() if hasattr(payload, "dict") else payload.model_dump(exclude_unset=True).items():
        setattr(c, k, v)
    db.commit()
    db.refresh(c)
    record_audit(db, user=current_user, action="UPDATE_CLIENT", entity_type="client", entity_id=str(c.id), practice_id=c.practice_id)
    return c


@router.delete("/{client_id}")
def archive_client(
    client_id: int,
    current_user: User = Depends(require_roles("admin", "practice")),
    db: Session = Depends(get_db),
):
    c = db.query(Client).filter(Client.id == client_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="Client not found")
    resolve_practice_scope(current_user, c.practice_id)
    c.status = "archived"
    db.commit()
    record_audit(db, user=current_user, action="ARCHIVE_CLIENT", entity_type="client", entity_id=str(c.id), practice_id=c.practice_id)
    return {"message": "Client moved to No Longer Client (archived)", "id": client_id}


@router.post("/import-csv")
async def import_clients_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(require_roles("admin", "practice")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user)
    if pid is None:
        first_p = db.query(Practice).first()
        if not first_p:
            raise HTTPException(status_code=400, detail="Create a practice first")
        pid = first_p.id
    raw = (await file.read()).decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(raw))
    imported = 0
    for row in reader:
        code = (row.get("client_code") or f"IMP-{imported+1}").strip().upper()
        if db.query(Client).filter(Client.practice_id == pid, Client.client_code == code).first():
            continue
        db.add(
            Client(
                practice_id=pid,
                client_code=code,
                company_name=(row.get("company_name") or row.get("name") or "Imported Client").strip(),
                contact_name=(row.get("contact_name") or row.get("name") or "Primary Contact").strip(),
                email=(row.get("email") or f"{code.lower()}@imported.local").strip().lower(),
                client_type=row.get("client_type") or "private_limited_company",
                status="active",
            )
        )
        imported += 1
    db.commit()
    record_audit(db, user=current_user, action="IMPORT_CLIENTS_CSV", entity_type="client", details=f"imported={imported}", practice_id=pid)
    return {"imported": imported}
