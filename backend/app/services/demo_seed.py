from datetime import date, datetime, timedelta, timezone
import secrets
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models.crm_models import (
    AutomationSetting,
    ChApproveChange,
    Client,
    CustomField,
    DemoSeedBatch,
    EmailTemplate,
    HmrcDeadline,
    IntegrationSetting,
    LoeDocument,
    MeetingReminder,
    Notification,
    OutgoingEmail,
    Practice,
    ServiceItem,
    StaffDetail,
    Task,
    TaskStatus,
    TimeLog,
    User,
    Workflow,
    XeroInvoice,
)


def seed_demo_data(db: Session) -> dict:
    existing = db.query(Practice).filter(Practice.code == "DEMO-3ES-UK", Practice.is_demo == True).first()  # noqa: E712
    if existing:
        return {"status": "already_seeded", "practice_id": existing.id, "generated_accounts": []}

    practice_pw = secrets.token_urlsafe(12)
    staff_pw = secrets.token_urlsafe(12)
    client_pw = secrets.token_urlsafe(12)

    p = Practice(
        name="[DEMO] 3ES Practice Intelligence UK",
        code="DEMO-3ES-UK",
        email="demo.practice@3es-uk-demo.local",
        phone="+44 20 7946 0192",
        address="10 Bishopsgate, London EC2N 4BQ, UK",
        company_reg_no="UK-14980001",
        status="active",
        is_demo=True,
    )
    db.add(p)
    db.flush()

    u_prac = User(practice_id=p.id, email="demo.practice@3es-uk-demo.local", first_name="[DEMO] Oliver", last_name="Bennett", password_hash=hash_password(practice_pw), role="practice", status="active", is_demo=True)
    u_staff = User(practice_id=p.id, email="demo.staff@3es-uk-demo.local", first_name="[DEMO] Amelia", last_name="Clarke", password_hash=hash_password(staff_pw), role="staff", status="active", is_demo=True)
    u_client = User(practice_id=p.id, email="demo.client@3es-uk-demo.local", first_name="[DEMO] Rajesh", last_name="Patel", password_hash=hash_password(client_pw), role="client", status="active", is_demo=True)
    db.add_all([u_prac, u_staff, u_client])
    db.flush()

    s1 = StaffDetail(practice_id=p.id, user_id=u_staff.id, employee_code="DEMO-STF-01", full_name="[DEMO] Amelia Clarke", email="demo.staff@3es-uk-demo.local", job_title="Senior Chartered Accountant", department="Accounts & Tax", hourly_rate=95.0, weekly_capacity_hours=37.5, current_task_label="CT600 Review — Canon Business Centre", is_clocked_in=True, is_demo=True)
    s2 = StaffDetail(practice_id=p.id, user_id=None, employee_code="DEMO-STF-02", full_name="[DEMO] Liam Hughes", email="demo.liam@3es-uk-demo.local", job_title="Payroll & VAT Specialist", department="Bookkeeping & VAT", hourly_rate=65.0, weekly_capacity_hours=37.5, current_task_label="Q4 VAT Return — Maruti Consultancy", is_clocked_in=True, is_demo=True)
    db.add_all([s1, s2])
    db.flush()

    c1 = Client(practice_id=p.id, portal_user_id=u_client.id, assigned_staff_id=s1.id, client_code="DEMO-CL-001", company_name="[DEMO] CANON BUSINESS CENTRE SOS LIMITED", contact_name="Rajesh Patel", email="demo.client@3es-uk-demo.local", phone="+44 20 7946 0301", client_type="private_limited_company", company_number="14981602", utr_number="UTR-8821-4401", vat_number="GB-991029384", status="active", is_portal_registered=True, urgent_notes="Confirm director loan balance before CT600 filing.", is_demo=True)
    c2 = Client(practice_id=p.id, assigned_staff_id=s2.id, client_code="DEMO-CL-002", company_name="[DEMO] MARUTI CONSULTANCY LIMITED", contact_name="Meera Shah", email="demo.maruti@3es-uk-demo.local", phone="+44 20 7946 0402", client_type="private_limited_company", company_number="11204955", utr_number="UTR-4490-1122", status="missing_data", is_portal_registered=False, missing_data_notes="Awaiting Q4 bank statements & Barclaycard CSV.", is_demo=True)
    c3 = Client(practice_id=p.id, assigned_staff_id=s1.id, client_code="DEMO-CL-003", company_name="[DEMO] THAMES VALLEY CHARITY TRUST", contact_name="Sarah Jenkins", email="demo.thames@3es-uk-demo.local", client_type="charity", status="prospect", is_portal_registered=False, is_demo=True)
    db.add_all([c1, c2, c3])
    db.flush()

    for svc, slug, fee in [("Accounts", "service_accounts", 750.0), ("Bookkeeping", "service_bookkeeping", 350.0), ("CT600 Return", "service_ct600", 450.0), ("VAT Return", "service_vat", 250.0), ("Confirmation Statement (CS01)", "service_cs01", 120.0), ("PAYE / CIS", "service_paye", 180.0)]:
        db.add(ServiceItem(practice_id=p.id, name=svc, slug=slug, default_fee=fee, is_demo=True))

    for idx, (st_name, col) in enumerate([("Records Requested", "amber"), ("Part Records Received", "blue"), ("Records Received", "indigo"), ("No Progress", "slate"), ("In Progress", "blue"), ("Completed", "emerald")], 1):
        db.add(TaskStatus(practice_id=p.id, name=st_name, color=col, sort_order=idx, is_demo=True))

    today = date.today()
    wf1 = Workflow(practice_id=p.id, client_id=c1.id, service_name="CT600 Return", name="[DEMO] Year-End Accounts & CT600 Workflow", target_days=21, due_date=today + timedelta(days=21), progress_pct=50, is_demo=True)
    db.add(wf1)
    db.flush()

    t1 = Task(practice_id=p.id, workflow_id=wf1.id, client_id=c1.id, assigned_staff_id=s1.id, title="[DEMO] Request Year-End Trial Balance & Bank Feed", task_status_label="Completed", priority="high", due_date=today + timedelta(days=5), is_bookmarked=True, is_demo=True)
    t2 = Task(practice_id=p.id, workflow_id=wf1.id, client_id=c1.id, assigned_staff_id=s1.id, title="[DEMO] Prepare Statutory Accounts & CT600", task_status_label="In Progress", priority="urgent", due_date=today + timedelta(days=14), is_demo=True)
    t3 = Task(practice_id=p.id, client_id=c2.id, assigned_staff_id=s2.id, title="[DEMO] Monthly Payroll & RTI Submission", task_status_label="Records Requested", priority="medium", due_date=today + timedelta(days=7), is_recurring=True, recurrence_rule="monthly", is_demo=True)
    db.add_all([t1, t2, t3])
    db.flush()

    db.add(TimeLog(practice_id=p.id, staff_id=s1.id, client_id=c1.id, task_id=t1.id, log_date=today - timedelta(days=1), hours=3.5, billable=True, hourly_rate=95.0, notes="Reconciled Xero bank feed & director loan.", is_demo=True))
    db.add(TimeLog(practice_id=p.id, staff_id=s2.id, client_id=c2.id, task_id=t3.id, log_date=today, hours=2.0, billable=True, hourly_rate=65.0, notes="Prepared PAYE P32 summary.", is_demo=True))

    db.add(XeroInvoice(practice_id=p.id, client_id=c1.id, invoice_number=f"DEMO-INV-{today.strftime('%y%m')}-001", issue_date=today - timedelta(days=10), due_date=today + timedelta(days=20), subtotal=500.0, vat_amount=100.0, total_amount=600.0, paid_amount=250.0, currency="GBP", status="PARTIAL", xero_sync_status="synced", is_demo=True))

    db.add(HmrcDeadline(practice_id=p.id, client_id=c1.id, tax_type="CT600", reference_code="14981602", due_date=today + timedelta(days=18), amount_due=4250.0, filing_status="in_review", is_demo=True))
    db.add(HmrcDeadline(practice_id=p.id, client_id=c2.id, tax_type="VAT", reference_code="GB-44901122", due_date=today + timedelta(days=9), amount_due=1840.0, filing_status="records_requested", is_demo=True))
    db.add(HmrcDeadline(practice_id=p.id, client_id=c1.id, tax_type="CS01", reference_code="CH-14981602", due_date=today + timedelta(days=28), amount_due=34.0, filing_status="pending", is_demo=True))

    db.add(ChApproveChange(practice_id=p.id, client_id=c1.id, field_name="Registered Office Address", old_value="12 High Street, London", new_value="45 Bishopsgate, London EC2N 4AH", approval_status="pending", is_demo=True))
    db.add(MeetingReminder(practice_id=p.id, client_id=c1.id, title="[DEMO] Year-End Tax Planning Review", meeting_at=datetime.now(timezone.utc) + timedelta(days=3), phone_number="+44 20 7946 0301", sms_status="scheduled", is_demo=True))
    db.add(CustomField(practice_id=p.id, entity_type="client", field_label="HMRC Agent Code", field_type="text", is_required=False, is_demo=True))
    db.add(EmailTemplate(practice_id=p.id, category="latest_action", name="[DEMO] Part Records Received Email", subject="Thank you for your records — missing items", body_html="<p>Dear %first_name%,<br/>We are still awaiting: %missing_data%</p>", is_demo=True))
    db.add(OutgoingEmail(practice_id=p.id, client_id=c1.id, recipient_email="demo.client@3es-uk-demo.local", subject="[DEMO] CT600 Missing Records Reminder", body="Please upload your Q4 bank statements to the Client Portal.", queue_status="queued", is_demo=True))
    db.add(Notification(practice_id=p.id, user_id=u_staff.id, title="[DEMO] Urgent: CT600 Deadline Approaching", message="Canon Business Centre SOS Limited CT600 due in 18 days.", category="urgent", is_demo=True))
    db.add(AutomationSetting(practice_id=p.id, rule_key="hmrc_deadline_reminder", rule_label="Auto-remind clients before HMRC/CH deadlines", is_enabled=True, days_before=14))
    db.add(IntegrationSetting(practice_id=p.id, provider="xero", display_name="Xero Accounting Sync", is_enabled=True, config_json='{"tenant": "3ES UK Demo"}', status="connected"))
    db.add(IntegrationSetting(practice_id=p.id, provider="hmrc_mtd", display_name="HMRC Making Tax Digital", is_enabled=False, config_json='{"vrn": ""}', status="not_configured"))
    db.add(DemoSeedBatch(batch_name="laravel13_uk_demo_v1", records_created=22))
    db.commit()

    return {
        "status": "seeded",
        "practice_id": p.id,
        "generated_accounts": [
            {"role": "practice", "email": "demo.practice@3es-uk-demo.local", "password": practice_pw},
            {"role": "staff", "email": "demo.staff@3es-uk-demo.local", "password": staff_pw},
            {"role": "client", "email": "demo.client@3es-uk-demo.local", "password": client_pw},
        ],
    }


def clear_demo_data(db: Session) -> dict:
    for model in [Notification, OutgoingEmail, MeetingReminder, ChApproveChange, HmrcDeadline, XeroInvoice, TimeLog, Task, Workflow, LoeDocument, Client, StaffDetail, User, Practice]:
        db.query(model).filter(model.is_demo == True).delete(synchronize_session=False)  # noqa: E712
    db.query(DemoSeedBatch).delete(synchronize_session=False)
    db.commit()
    return {"status": "cleared"}
