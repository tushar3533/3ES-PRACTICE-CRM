from datetime import date, datetime
from typing import Optional
import pydantic as _pydantic
from pydantic import BaseModel, Field


class ORMBase(BaseModel):
    if int(_pydantic.__version__.split(".")[0]) >= 2:
        model_config = {"from_attributes": True}
    else:
        class Config:
            orm_mode = True


class BootstrapRequest(BaseModel):
    first_name: str = Field(..., min_length=2, max_length=100)
    last_name: str = ""
    email: str = Field(..., min_length=5, max_length=200)
    password: str = Field(..., min_length=8, max_length=128)
    setup_token: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


class UserOut(ORMBase):
    id: int
    practice_id: Optional[int] = None
    email: str
    first_name: str
    last_name: str
    role: str
    status: str
    is_demo: bool
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class UserCreate(BaseModel):
    practice_id: Optional[int] = None
    email: str
    first_name: str
    last_name: str = ""
    password: str = Field(..., min_length=8)
    role: str = Field(..., pattern="^(admin|practice|staff|client)$")


class PracticeCreate(BaseModel):
    name: str
    code: str
    email: str
    phone: Optional[str] = None
    address: Optional[str] = None
    company_reg_no: Optional[str] = None


class PracticeOut(ORMBase):
    id: int
    name: str
    code: str
    email: str
    phone: Optional[str] = None
    company_reg_no: Optional[str] = None
    status: str
    is_demo: bool
    created_at: datetime


class StaffCreate(BaseModel):
    practice_id: Optional[int] = None
    employee_code: str
    full_name: str
    email: str
    job_title: str
    department: str = "Accounts & Tax"
    hourly_rate: float = 85.0
    weekly_capacity_hours: float = 37.5
    create_user_account: bool = False
    password: Optional[str] = None


class StaffOut(ORMBase):
    id: int
    practice_id: int
    user_id: Optional[int] = None
    employee_code: str
    full_name: str
    email: str
    job_title: str
    department: str
    hourly_rate: float
    weekly_capacity_hours: float
    current_task_label: Optional[str] = None
    is_clocked_in: bool
    status: str
    is_demo: bool


class ClientCreate(BaseModel):
    practice_id: Optional[int] = None
    assigned_staff_id: Optional[int] = None
    client_code: str
    company_name: str
    contact_name: str
    email: str
    phone: Optional[str] = None
    client_type: str = "private_limited_company"
    company_number: Optional[str] = None
    utr_number: Optional[str] = None
    vat_number: Optional[str] = None
    status: str = "active"
    missing_data_notes: Optional[str] = None
    urgent_notes: Optional[str] = None
    create_portal_user: bool = False
    portal_password: Optional[str] = None


class ClientUpdate(BaseModel):
    company_name: Optional[str] = None
    contact_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    client_type: Optional[str] = None
    company_number: Optional[str] = None
    utr_number: Optional[str] = None
    vat_number: Optional[str] = None
    status: Optional[str] = None
    missing_data_notes: Optional[str] = None
    urgent_notes: Optional[str] = None


class ClientOut(ORMBase):
    id: int
    practice_id: int
    portal_user_id: Optional[int] = None
    assigned_staff_id: Optional[int] = None
    client_code: str
    company_name: str
    contact_name: str
    email: str
    phone: Optional[str] = None
    client_type: str
    company_number: Optional[str] = None
    utr_number: Optional[str] = None
    vat_number: Optional[str] = None
    status: str
    is_portal_registered: bool
    missing_data_notes: Optional[str] = None
    urgent_notes: Optional[str] = None
    is_demo: bool
    created_at: datetime


class WorkflowCreate(BaseModel):
    practice_id: Optional[int] = None
    client_id: Optional[int] = None
    service_name: str = "Accounts"
    name: str
    target_days: int = 14
    due_date: Optional[date] = None


class TaskCreate(BaseModel):
    practice_id: Optional[int] = None
    workflow_id: Optional[int] = None
    client_id: Optional[int] = None
    assigned_staff_id: Optional[int] = None
    title: str
    description: Optional[str] = None
    task_status_label: str = "Records Requested"
    priority: str = "medium"
    due_date: Optional[date] = None
    is_recurring: bool = False
    recurrence_rule: Optional[str] = None
    not_on_weekends: bool = True


class TaskUpdate(BaseModel):
    task_status_label: Optional[str] = None
    priority: Optional[str] = None
    is_bookmarked: Optional[bool] = None
    assigned_staff_id: Optional[int] = None


class TimeLogCreate(BaseModel):
    practice_id: Optional[int] = None
    staff_id: int
    client_id: Optional[int] = None
    task_id: Optional[int] = None
    log_date: date
    hours: float
    billable: bool = True
    hourly_rate: float = 85.0
    notes: Optional[str] = None


class InvoiceCreate(BaseModel):
    practice_id: Optional[int] = None
    client_id: int
    invoice_number: str
    issue_date: date
    due_date: date
    subtotal: float
    vat_rate: float = 20.0
    currency: str = "GBP"


class HmrcCreate(BaseModel):
    practice_id: Optional[int] = None
    client_id: int
    tax_type: str
    reference_code: Optional[str] = None
    due_date: date
    amount_due: float = 0.0
    filing_status: str = "pending"


class MeetingCreate(BaseModel):
    practice_id: Optional[int] = None
    client_id: Optional[int] = None
    title: str
    meeting_at: datetime
    phone_number: Optional[str] = None


class EmailSendRequest(BaseModel):
    practice_id: Optional[int] = None
    client_id: Optional[int] = None
    recipient_email: str
    subject: str
    body: str
    queue_status: str = "queued"
