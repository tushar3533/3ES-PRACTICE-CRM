import csv
import io
from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_roles, resolve_practice_scope
from app.models.crm_models import Client, HmrcDeadline, Task, TimeLog, User, XeroInvoice

router = APIRouter(tags=["Reports & Global Search"])


@router.get("/search")
def global_search(
    q: str = Query(..., min_length=1),
    current_user: User = Depends(require_roles("admin", "practice", "staff")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user)
    term = f"%{q.strip()}%"

    cq = db.query(Client).filter((Client.company_name.ilike(term)) | (Client.contact_name.ilike(term)) | (Client.client_code.ilike(term)))
    tq = db.query(Task).filter(Task.title.ilike(term))
    hq = db.query(HmrcDeadline).filter((HmrcDeadline.tax_type.ilike(term)) | (HmrcDeadline.reference_code.ilike(term)))
    if pid is not None:
        cq = cq.filter(Client.practice_id == pid)
        tq = tq.filter(Task.practice_id == pid)
        hq = hq.filter(HmrcDeadline.practice_id == pid)

    return {
        "clients": [{"id": c.id, "company_name": c.company_name, "client_code": c.client_code} for c in cq.limit(5).all()],
        "tasks": [{"id": t.id, "title": t.title, "status": t.task_status_label} for t in tq.limit(5).all()],
        "hmrc": [{"id": h.id, "tax_type": h.tax_type, "due_date": h.due_date.isoformat()} for h in hq.limit(5).all()],
    }


@router.get("/reports/summary")
def reports_summary(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    cq, tq, hq, iq, tlq = db.query(Client), db.query(Task), db.query(HmrcDeadline), db.query(XeroInvoice), db.query(TimeLog)
    if pid is not None:
        cq, tq, hq, iq, tlq = cq.filter(Client.practice_id == pid), tq.filter(Task.practice_id == pid), hq.filter(HmrcDeadline.practice_id == pid), iq.filter(XeroInvoice.practice_id == pid), tlq.filter(TimeLog.practice_id == pid)

    clients, tasks, hmrc, invoices, logs = cq.all(), tq.all(), hq.all(), iq.all(), tlq.all()
    filed = sum(1 for h in hmrc if h.filing_status == "filed")
    compliance_rate = round((filed / len(hmrc)) * 100, 1) if hmrc else 100.0

    return {
        "kpis": {
            "total_clients": len(clients),
            "total_tasks": len(tasks),
            "compliance_rate_pct": compliance_rate,
            "total_invoiced_gbp": round(sum(i.total_amount for i in invoices if i.status != "VOIDED"), 2),
            "total_collected_gbp": round(sum(i.paid_amount for i in invoices if i.status != "VOIDED"), 2),
            "total_hours_logged": round(sum(l.hours for l in logs), 1),
        },
        "tasks_by_status": {s: sum(1 for t in tasks if t.task_status_label == s) for s in set(t.task_status_label for t in tasks)},
        "hmrc_by_status": {s: sum(1 for h in hmrc if h.filing_status == s) for s in set(h.filing_status for h in hmrc)},
    }


@router.get("/reports/clients.csv")
def export_clients_csv(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(Client)
    if pid is not None:
        q = q.filter(Client.practice_id == pid)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Code", "Company Name", "Contact", "Email", "Type", "Company No", "UTR", "Status"])
    for c in q.all():
        w.writerow([c.client_code, c.company_name, c.contact_name, c.email, c.client_type, c.company_number or "", c.utr_number or "", c.status])
    buf.seek(0)
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=3es_clients.csv"})


@router.get("/reports/invoices.csv")
def export_invoices_csv(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(XeroInvoice)
    if pid is not None:
        q = q.filter(XeroInvoice.practice_id == pid)
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Invoice Number", "Issue Date", "Due Date", "Subtotal", "VAT", "Total", "Paid", "Currency", "Status"])
    for i in q.all():
        w.writerow([i.invoice_number, i.issue_date, i.due_date, i.subtotal, i.vat_amount, i.total_amount, i.paid_amount, i.currency, i.status])
    buf.seek(0)
    return StreamingResponse(iter([buf.getvalue()]), media_type="text/csv", headers={"Content-Disposition": "attachment; filename=3es_xero_invoices.csv"})
