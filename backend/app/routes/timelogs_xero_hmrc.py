from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import record_audit, require_roles, resolve_practice_scope
from app.models.crm_models import Client, HmrcDeadline, Practice, StaffDetail, Task, TimeLog, User, XeroInvoice
from app.schemas.crm_schemas import HmrcCreate, InvoiceCreate, TimeLogCreate

router = APIRouter(tags=["TimeLogs, Xero & HMRC"])


@router.get("/timelogs")
def list_timelogs(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(TimeLog)
    if pid is not None:
        q = q.filter(TimeLog.practice_id == pid)
    return q.order_by(TimeLog.id.desc()).all()


@router.post("/timelogs", status_code=status.HTTP_201_CREATED)
def create_timelog(payload: TimeLogCreate, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user, payload.practice_id)
    if pid is None:
        first_p = db.query(Practice).first()
        if not first_p:
            raise HTTPException(status_code=400, detail="Create a practice first")
        pid = first_p.id
    if payload.client_id is not None:
        client = db.query(Client).filter(Client.id == payload.client_id).first()
        if not client or client.practice_id != pid:
            raise HTTPException(status_code=404, detail="Client not found")
    staff = db.query(StaffDetail).filter(StaffDetail.id == payload.staff_id).first()
    if not staff or staff.practice_id != pid:
        raise HTTPException(status_code=404, detail="Staff member not found")
    if payload.task_id is not None:
        task = db.query(Task).filter(Task.id == payload.task_id, Task.practice_id == pid).first()
        if not task:
            raise HTTPException(status_code=404, detail="Task not found")
    tl = TimeLog(
        practice_id=pid,
        staff_id=payload.staff_id,
        client_id=payload.client_id,
        task_id=payload.task_id,
        log_date=payload.log_date,
        hours=payload.hours,
        billable=payload.billable,
        hourly_rate=payload.hourly_rate,
        notes=payload.notes,
    )
    db.add(tl)
    db.commit()
    db.refresh(tl)
    return tl


@router.get("/profitability")
def client_profitability(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    cq = db.query(Client)
    iq = db.query(XeroInvoice)
    tq = db.query(TimeLog)
    if pid is not None:
        cq = cq.filter(Client.practice_id == pid)
        iq = iq.filter(XeroInvoice.practice_id == pid)
        tq = tq.filter(TimeLog.practice_id == pid)

    clients = cq.all()
    invoices = iq.all()
    timelogs = tq.all()
    rows = []
    for c in clients:
        billed = sum(i.total_amount for i in invoices if i.client_id == c.id and i.status != "VOIDED")
        time_cost = sum(tl.hours * tl.hourly_rate for tl in timelogs if tl.client_id == c.id)
        hours = sum(tl.hours for tl in timelogs if tl.client_id == c.id)
        rows.append({
            "client_id": c.id,
            "company_name": c.company_name,
            "hours_logged": round(hours, 1),
            "time_cost_gbp": round(time_cost, 2),
            "invoiced_gbp": round(billed, 2),
            "profit_gbp": round(billed - time_cost, 2),
        })
    return rows


@router.get("/xero/invoices")
def list_xero_invoices(
    practice_id: int | None = Query(None, ge=1),
    current_user: User = Depends(require_roles("admin", "practice", "staff")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user, practice_id)

    if pid is None:
        raise HTTPException(
            status_code=403,
            detail="Practice selection required",
        )

    return (
        db.query(XeroInvoice)
        .filter(XeroInvoice.practice_id == pid)
        .order_by(XeroInvoice.id.desc())
        .all()
    )



@router.post("/xero/invoices", status_code=status.HTTP_201_CREATED)
def create_xero_invoice(
    payload: InvoiceCreate,
    current_user: User = Depends(
        require_roles("admin", "practice", "staff")
    ),
    db: Session = Depends(get_db),
):
    # Find the CRM client
    client = (
        db.query(Client)
        .filter(Client.id == payload.client_id)
        .first()
    )

    if not client:
        raise HTTPException(
            status_code=404,
            detail="Client not found",
        )

    # Resolve and validate practice access
    requested_practice_id = (
        payload.practice_id
        if payload.practice_id is not None
        else client.practice_id
    )

    pid = resolve_practice_scope(
        current_user,
        requested_practice_id,
    )

    if pid != client.practice_id:
        raise HTTPException(
            status_code=404,
            detail="Client not found",
        )

    # Check duplicate invoice number within the same practice
    existing_invoice = (
        db.query(XeroInvoice)
        .filter(
            XeroInvoice.practice_id == pid,
            XeroInvoice.invoice_number == payload.invoice_number.strip(),
        )
        .first()
    )

    if existing_invoice:
        raise HTTPException(
            status_code=400,
            detail="Invoice number already exists in this practice",
        )

    # Calculate VAT and total
    vat = round(
        payload.subtotal * (payload.vat_rate / 100.0),
        2,
    )
    total = round(payload.subtotal + vat, 2)

    # Create invoice in CRM database
    inv = XeroInvoice(
        practice_id=pid,
        client_id=client.id,
        invoice_number=payload.invoice_number.strip(),
        issue_date=payload.issue_date,
        due_date=payload.due_date,
        subtotal=payload.subtotal,
        vat_amount=vat,
        total_amount=total,
        paid_amount=0.0,
        currency=payload.currency,
        status="AUTHORISED",
    )

    db.add(inv)
    db.commit()
    db.refresh(inv)

    record_audit(
        db,
        user=current_user,
        action="CREATE_XERO_INVOICE",
        entity_type="xero_invoice",
        entity_id=str(inv.id),
        practice_id=pid,
    )

    return {
        column.name: getattr(inv, column.name)
        for column in XeroInvoice.__table__.columns
    }



@router.patch("/xero/invoices/{invoice_id}/pay")
def record_xero_payment(
    invoice_id: int,
    paid_amount: float,
    practice_id: int | None = Query(None, ge=1),
    current_user: User = Depends(require_roles("admin", "practice", "staff")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user, practice_id)

    if pid is None:
        raise HTTPException(
            status_code=403,
            detail="Practice selection required",
        )

    inv = (
        db.query(XeroInvoice)
        .filter(
            XeroInvoice.id == invoice_id,
            XeroInvoice.practice_id == pid,
        )
        .first()
    )

    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")

    if paid_amount < 0 or paid_amount > inv.total_amount:
        raise HTTPException(
            status_code=422,
            detail="Payment must be between zero and the outstanding invoice total",
        )

    inv.paid_amount = round(paid_amount, 2)
    inv.status = (
        "PAID"
        if inv.paid_amount >= inv.total_amount
        else ("PARTIAL" if inv.paid_amount > 0 else "AUTHORISED")
    )

    db.commit()
    db.refresh(inv)

    return inv


@router.get("/hmrc/deadlines")
def list_hmrc_deadlines(
    tax_type: Optional[str] = Query(None),
    filing_status: Optional[str] = Query(None),
    current_user: User = Depends(require_roles("admin", "practice", "staff")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user)
    q = db.query(HmrcDeadline)
    if pid is not None:
        q = q.filter(HmrcDeadline.practice_id == pid)
    if tax_type:
        q = q.filter(HmrcDeadline.tax_type == tax_type)
    if filing_status:
        q = q.filter(HmrcDeadline.filing_status == filing_status)
    return q.order_by(HmrcDeadline.due_date.asc()).all()


@router.post("/hmrc/deadlines", status_code=status.HTTP_201_CREATED)
def create_hmrc_deadline(payload: HmrcCreate, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    client = db.query(Client).filter(Client.id == payload.client_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    pid = resolve_practice_scope(current_user, payload.practice_id or client.practice_id)
    if pid != client.practice_id:
        raise HTTPException(status_code=404, detail="Client not found")
    h = HmrcDeadline(
        practice_id=pid,
        client_id=client.id,
        tax_type=payload.tax_type,
        reference_code=payload.reference_code,
        due_date=payload.due_date,
        amount_due=payload.amount_due,
        filing_status=payload.filing_status,
    )
    db.add(h)
    db.commit()
    db.refresh(h)
    return h


@router.patch("/hmrc/deadlines/{deadline_id}")
def update_hmrc_status(deadline_id: int, filing_status: str, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    if filing_status not in {"pending", "records_requested", "in_review", "filed", "overdue"}:
        raise HTTPException(status_code=422, detail="Invalid filing status")
    h = db.query(HmrcDeadline).filter(HmrcDeadline.id == deadline_id).first()
    if not h:
        raise HTTPException(status_code=404, detail="Deadline not found")
    resolve_practice_scope(current_user, h.practice_id)
    h.filing_status = filing_status
    db.commit()
    db.refresh(h)
    return h
