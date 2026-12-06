from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, Date, DateTime, Float, ForeignKey, Integer, String, Text, JSON, UniqueConstraint
from app.core.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Practice(Base):
    __tablename__ = "practices"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    code = Column(String(50), unique=True, nullable=False, index=True)
    email = Column(String(200), nullable=False)
    phone = Column(String(50), nullable=True)
    address = Column(Text, nullable=True)
    company_reg_no = Column(String(100), nullable=True)
    status = Column(String(30), default="active", nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="SET NULL"), nullable=True, index=True)
    email = Column(String(200), unique=True, nullable=False, index=True)
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False, default="")
    phone = Column(String(50), nullable=True)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(30), nullable=False, index=True)  # admin, practice, staff, client
    status = Column(String(30), default="active", nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    last_login_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class StaffDetail(Base):
    __tablename__ = "staff_details"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    employee_code = Column(String(50), nullable=False, index=True)
    full_name = Column(String(200), nullable=False)
    email = Column(String(200), nullable=False)
    job_title = Column(String(120), nullable=False)
    department = Column(String(100), default="Accounts & Tax", nullable=False)
    hourly_rate = Column(Float, default=85.0, nullable=False)
    weekly_capacity_hours = Column(Float, default=37.5, nullable=False)
    current_task_label = Column(String(200), nullable=True)
    is_clocked_in = Column(Boolean, default=False, nullable=False)
    status = Column(String(30), default="active", nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class Client(Base):
    __tablename__ = "clients"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    portal_user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    assigned_staff_id = Column(Integer, ForeignKey("staff_details.id", ondelete="SET NULL"), nullable=True, index=True)
    client_code = Column(String(50), nullable=False, index=True)
    company_name = Column(String(255), nullable=False)
    contact_name = Column(String(200), nullable=False)
    email = Column(String(200), nullable=False)
    phone = Column(String(50), nullable=True)
    client_type = Column(String(80), default="private_limited_company", nullable=False)  # private_limited_company, sole_trader, partnership, charity, individual
    company_number = Column(String(50), nullable=True)
    utr_number = Column(String(50), nullable=True)
    vat_number = Column(String(50), nullable=True)
    status = Column(String(30), default="active", nullable=False)  # active, prospect, missing_data, archived
    is_portal_registered = Column(Boolean, default=False, nullable=False)
    missing_data_notes = Column(Text, nullable=True)
    urgent_notes = Column(Text, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class HmrcDeadline(Base):
    __tablename__ = "hmrc_details"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    tax_type = Column(String(60), nullable=False)  # CT600, VAT, PAYE, CIS, CS01, Accounts, SelfAssessment
    reference_code = Column(String(100), nullable=True)
    period_end = Column(Date, nullable=True)
    due_date = Column(Date, nullable=False)
    amount_due = Column(Float, default=0.0, nullable=False)
    filing_status = Column(String(40), default="pending", nullable=False)  # pending, records_requested, in_review, filed, overdue
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class ServiceItem(Base):
    __tablename__ = "services"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(150), nullable=False)
    slug = Column(String(150), nullable=False)
    default_fee = Column(Float, default=500.0, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)


class ClientServiceAllocation(Base):
    __tablename__ = "client_service_allocations"
    __table_args__ = (UniqueConstraint("client_id", "service_id", name="uq_client_service_allocation"),)

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    service_id = Column(Integer, ForeignKey("services.id", ondelete="RESTRICT"), nullable=False, index=True)
    assigned_staff_id = Column(Integer, ForeignKey("staff_details.id", ondelete="SET NULL"), nullable=True, index=True)
    fee = Column(Float, nullable=False, default=0.0)
    frequency = Column(String(30), nullable=False, default="annual")
    is_enabled = Column(Boolean, nullable=False, default=True)
    target_days = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class TaskStatus(Base):
    __tablename__ = "task_status"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=True, index=True)
    name = Column(String(100), nullable=False)
    color = Column(String(30), default="blue", nullable=False)
    sort_order = Column(Integer, default=1, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)


class Workflow(Base):
    __tablename__ = "workflow"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    service_name = Column(String(150), default="Accounts", nullable=False)
    name = Column(String(200), nullable=False)
    target_days = Column(Integer, default=14, nullable=False)
    due_date = Column(Date, nullable=True)
    status = Column(String(30), default="active", nullable=False)
    progress_pct = Column(Integer, default=0, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class WorkflowBlueprintTask(Base):
    __tablename__ = "workflow_blueprint_tasks"

    id = Column(Integer, primary_key=True, index=True)
    workflow_id = Column(Integer, ForeignKey("workflow.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    due_offset_days = Column(Integer, nullable=False, default=0)
    priority = Column(String(20), nullable=False, default="medium")
    subtasks = Column(JSON, nullable=False, default=list)
    sort_order = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    workflow_id = Column(Integer, ForeignKey("workflow.id", ondelete="SET NULL"), nullable=True, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    assigned_staff_id = Column(Integer, ForeignKey("staff_details.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    task_status_label = Column(String(100), default="Records Requested", nullable=False)
    priority = Column(String(20), default="medium", nullable=False)
    due_date = Column(Date, nullable=True)
    is_recurring = Column(Boolean, default=False, nullable=False)
    recurrence_rule = Column(String(50), nullable=True)  # monthly, quarterly, annually
    not_on_weekends = Column(Boolean, default=True, nullable=False)
    recurrence_parent_id = Column(Integer, ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True)
    recurrence_period = Column(Date, nullable=True)
    is_bookmarked = Column(Boolean, default=False, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    __table_args__ = (UniqueConstraint("recurrence_parent_id", "recurrence_period", name="uq_recurring_task_instance"),)


class TimeLog(Base):
    __tablename__ = "time_log"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    staff_id = Column(Integer, ForeignKey("staff_details.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="SET NULL"), nullable=True, index=True)
    log_date = Column(Date, nullable=False)
    hours = Column(Float, default=1.0, nullable=False)
    billable = Column(Boolean, default=True, nullable=False)
    hourly_rate = Column(Float, default=85.0, nullable=False)
    notes = Column(Text, nullable=True)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class XeroInvoice(Base):
    __tablename__ = "xero_invoice"
    __table_args__ = (
        UniqueConstraint(
            "connection_id",
            "xero_invoice_id",
            name="uq_xero_invoice_connection_external_id",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    practice_id = Column(
        Integer,
        ForeignKey("practices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    client_id = Column(
        Integer,
        ForeignKey("clients.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    connection_id = Column(
        Integer,
        ForeignKey("xero_connections.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    xero_invoice_id = Column(String(100), nullable=True, index=True)
    xero_contact_id = Column(String(100), nullable=True, index=True)

    invoice_number = Column(String(60), nullable=False, index=True)

    issue_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)

    subtotal = Column(Float, default=0.0, nullable=False)
    vat_amount = Column(Float, default=0.0, nullable=False)
    total_amount = Column(Float, default=0.0, nullable=False)
    paid_amount = Column(Float, default=0.0, nullable=False)

    currency = Column(String(10), default="GBP", nullable=False)

    status = Column(
        String(30),
        default="AUTHORISED",
        nullable=False,
    )

    xero_sync_status = Column(
        String(30),
        default="pending_sync",
        nullable=False,
    )

    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)

# ============================================================
# XERO INTEGRATION MODELS
# ============================================================


class XeroConnection(Base):
    __tablename__ = "xero_connections"

    __table_args__ = (
        UniqueConstraint(
            "practice_id",
            "tenant_id",
            name="uq_xero_practice_tenant",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    practice_id = Column(
        Integer,
        ForeignKey("practices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    connected_by_user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    tenant_id = Column(String(100), nullable=False)
    tenant_name = Column(String(255), nullable=True)

    # Store encrypted tokens only.
    access_token = Column(Text, nullable=True)
    refresh_token = Column(Text, nullable=True)

    expires_at = Column(DateTime, nullable=True)

    scopes = Column(Text, nullable=True)

    status = Column(
        String(30),
        default="connected",
        nullable=False,
    )

    last_sync_at = Column(DateTime, nullable=True)

    created_at = Column(
        DateTime,
        default=utcnow,
        nullable=False,
    )

    updated_at = Column(
        DateTime,
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )


class XeroContact(Base):
    __tablename__ = "xero_contacts"

    __table_args__ = (
        UniqueConstraint(
            "connection_id",
            "contact_id",
            name="uq_xero_contact_connection_external_id",
        ),
    )

    id = Column(Integer, primary_key=True, index=True)

    practice_id = Column(
        Integer,
        ForeignKey("practices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    connection_id = Column(
        Integer,
        ForeignKey("xero_connections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    contact_id = Column(String(100), nullable=False, index=True)

    customer_name = Column(String(255), nullable=False)

    email = Column(String(200), nullable=True)
    phone = Column(String(50), nullable=True)

    client_id = Column(
        Integer,
        ForeignKey("clients.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    status = Column(
        String(30),
        default="unmatched",
        nullable=False,
    )

    created_at = Column(
        DateTime,
        default=utcnow,
        nullable=False,
    )

    updated_at = Column(
        DateTime,
        default=utcnow,
        onupdate=utcnow,
        nullable=False,
    )


class XeroSyncLog(Base):
    __tablename__ = "xero_sync_logs"

    id = Column(Integer, primary_key=True, index=True)

    practice_id = Column(
        Integer,
        ForeignKey("practices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    connection_id = Column(
        Integer,
        ForeignKey("xero_connections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    sync_type = Column(
        String(50),
        nullable=False,
    )

    status = Column(
        String(30),
        default="pending",
        nullable=False,
    )

    records_synced = Column(
        Integer,
        default=0,
        nullable=False,
    )

    message = Column(Text, nullable=True)

    started_at = Column(
        DateTime,
        default=utcnow,
        nullable=False,
    )

    completed_at = Column(DateTime, nullable=True)

    
class LoeDocument(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    doc_type = Column(String(60), default="loe", nullable=False)  # loe, tax_return, accounts, id_verification, resource
    is_signed = Column(Boolean, default=False, nullable=False)
    is_portal_visible = Column(Boolean, default=True, nullable=False)
    file_name = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer, default=0, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class MeetingReminder(Base):
    __tablename__ = "meeting"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(200), nullable=False)
    meeting_at = Column(DateTime, nullable=False)
    phone_number = Column(String(50), nullable=True)
    sms_status = Column(String(30), default="scheduled", nullable=False)  # scheduled, sent, logged_only
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class ChApproveChange(Base):
    __tablename__ = "approve_changes"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    field_name = Column(String(100), nullable=False)
    old_value = Column(String(255), nullable=True)
    new_value = Column(String(255), nullable=False)
    approval_status = Column(String(30), default="pending", nullable=False)  # pending, approved, rejected
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class CustomField(Base):
    __tablename__ = "custom_fields"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = Column(String(50), default="client", nullable=False)
    field_label = Column(String(120), nullable=False)
    field_type = Column(String(40), default="text", nullable=False)
    is_required = Column(Boolean, default=False, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)


class EmailTemplate(Base):
    __tablename__ = "email_templates"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=True, index=True)
    category = Column(String(60), default="latest_action", nullable=False)
    name = Column(String(150), nullable=False)
    subject = Column(String(255), nullable=False)
    body_html = Column(Text, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False)


class OutgoingEmail(Base):
    __tablename__ = "inbox_mails"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True)
    recipient_email = Column(String(200), nullable=False)
    subject = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    queue_status = Column(String(30), default="queued", nullable=False)  # queued, paused, sent, logged_only
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class Notification(Base):
    __tablename__ = "notification"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    category = Column(String(40), default="general", nullable=False)  # general, urgent, sent, archived
    is_read = Column(Boolean, default=False, nullable=False)
    is_archived = Column(Boolean, default=False, nullable=False)
    is_demo = Column(Boolean, default=False, nullable=False, index=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class IntegrationSetting(Base):
    __tablename__ = "integration_settings"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=True, index=True)
    provider = Column(String(60), nullable=False)  # xero, hmrc_mtd, zoho, smtp, companies_house
    display_name = Column(String(120), nullable=False)
    is_enabled = Column(Boolean, default=False, nullable=False)
    config_json = Column(Text, default="{}", nullable=False)
    status = Column(String(40), default="not_configured", nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class AutomationSetting(Base):
    __tablename__ = "automation_setting"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_key = Column(String(120), nullable=False)
    rule_label = Column(String(200), nullable=False)
    is_enabled = Column(Boolean, default=True, nullable=False)
    days_before = Column(Integer, default=14, nullable=False)


class AutomationExecution(Base):
    __tablename__ = "automation_executions"
    __table_args__ = (UniqueConstraint("practice_id", "rule_key", "entity_type", "entity_id", "user_id", "run_date", name="uq_automation_execution"),)

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    rule_key = Column(String(120), nullable=False)
    entity_type = Column(String(60), nullable=False)
    entity_id = Column(Integer, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    run_date = Column(Date, nullable=False)
    notification_id = Column(Integer, ForeignKey("notification.id", ondelete="SET NULL"), nullable=True)
    result = Column(String(30), nullable=False, default="created")
    created_at = Column(DateTime, default=utcnow, nullable=False)


class AuditLog(Base):
    __tablename__ = "activity_logs"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    action = Column(String(100), nullable=False)
    entity_type = Column(String(80), nullable=False)
    entity_id = Column(String(80), nullable=True)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class DemoSeedBatch(Base):
    __tablename__ = "demo_seed_batches"

    id = Column(Integer, primary_key=True, index=True)
    batch_name = Column(String(120), nullable=False)
    records_created = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class SubTask(Base):
    __tablename__ = "sub_task"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    is_completed = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class TaskNote(Base):
    __tablename__ = "task_notes"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    author_name = Column(String(150), nullable=False)
    note_text = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class StaffPermission(Base):
    __tablename__ = "staff_permissions"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    module_key = Column(String(60), nullable=False, index=True)
    can_view = Column(Boolean, default=True, nullable=False)
    can_edit = Column(Boolean, default=True, nullable=False)
    can_delete = Column(Boolean, default=False, nullable=False)


class ClientContact(Base):
    __tablename__ = "client_contacts"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    full_name = Column(String(200), nullable=False)
    role = Column(String(100), default="Primary contact", nullable=False)
    email = Column(String(200), nullable=True)
    phone = Column(String(50), nullable=True)
    is_primary = Column(Boolean, default=False, nullable=False)
    status = Column(String(30), default="active", nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class ClientTimelineEvent(Base):
    __tablename__ = "client_timeline"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(60), default="note", nullable=False)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    created_by = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class ClientSectionRecord(Base):
    """Structured local records for the source CRM's multi-step client dossier.

    Laravel stores these details across many one-to-one tables. A versioned JSON
    payload keeps the fields extensible while retaining tenant and client FKs.
    """
    __tablename__ = "client_section_records"
    __table_args__ = (UniqueConstraint("client_id", "section_key", name="uq_client_section"),)

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    section_key = Column(String(60), nullable=False)
    data = Column(JSON, nullable=False, default=dict)
    status = Column(String(30), nullable=False, default="draft")
    updated_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)


class LoeWorkflow(Base):
    __tablename__ = "loe_workflows"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    service_name = Column(String(150), nullable=False)
    status = Column(String(40), default="draft", nullable=False)
    fee = Column(Float, default=0.0, nullable=False)
    sent_at = Column(DateTime, nullable=True)
    signed_at = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class MailboxMessage(Base):
    __tablename__ = "mailbox_messages"

    id = Column(Integer, primary_key=True, index=True)
    practice_id = Column(Integer, ForeignKey("practices.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(Integer, ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    thread_key = Column(String(120), nullable=False, index=True)
    direction = Column(String(20), default="outbound", nullable=False)
    from_email = Column(String(200), nullable=False)
    to_email = Column(String(200), nullable=False)
    subject = Column(String(255), nullable=False)
    body = Column(Text, nullable=False)
    status = Column(String(30), default="draft", nullable=False)
    folder = Column(String(20), default="drafts", nullable=False, index=True)
    is_read = Column(Boolean, default=False, nullable=False)
    in_reply_to_id = Column(Integer, ForeignKey("mailbox_messages.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utcnow, nullable=False)


class MailboxCc(Base):
    __tablename__ = "mailbox_message_cc"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("mailbox_messages.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(200), nullable=False)


class MailboxAttachment(Base):
    __tablename__ = "mailbox_message_attachments"

    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, ForeignKey("mailbox_messages.id", ondelete="CASCADE"), nullable=False, index=True)
    file_name = Column(String(255), nullable=False)
    storage_path = Column(String(500), nullable=False)
    content_type = Column(String(150), nullable=True)
    file_size = Column(Integer, nullable=False, default=0)
    created_at = Column(DateTime, default=utcnow, nullable=False)
