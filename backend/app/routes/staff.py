from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import record_audit, require_roles, resolve_practice_scope
from app.core.security import hash_password
from app.models.crm_models import Practice, StaffDetail, User
from app.schemas.crm_schemas import StaffCreate, StaffOut

router = APIRouter(prefix="/staff", tags=["Staff & Live Team"])


@router.get("", response_model=list[StaffOut])
def list_staff(
    search: Optional[str] = Query(None),
    current_user: User = Depends(require_roles("admin", "practice", "staff")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user)
    q = db.query(StaffDetail)
    if pid is not None:
        q = q.filter(StaffDetail.practice_id == pid)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter((StaffDetail.full_name.ilike(term)) | (StaffDetail.job_title.ilike(term)) | (StaffDetail.employee_code.ilike(term)))
    return q.order_by(StaffDetail.id.desc()).all()


@router.post("", response_model=StaffOut, status_code=status.HTTP_201_CREATED)
def create_staff(
    payload: StaffCreate,
    current_user: User = Depends(require_roles("admin", "practice")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user, payload.practice_id)
    if pid is None:
        first_p = db.query(Practice).first()
        if not first_p:
            raise HTTPException(status_code=400, detail="Create a practice first")
        pid = first_p.id

    user_id = None
    if payload.create_user_account:
        if not payload.password or len(payload.password) < 8:
            raise HTTPException(status_code=400, detail="Password (min 8 chars) required")
        if db.query(User).filter(User.email == payload.email.lower().strip()).first():
            raise HTTPException(status_code=400, detail="Email already registered")
        u = User(
            practice_id=pid,
            email=payload.email.lower().strip(),
            first_name=payload.full_name.strip(),
            password_hash=hash_password(payload.password),
            role="staff",
            status="active",
        )
        db.add(u)
        db.flush()
        user_id = u.id

    s = StaffDetail(
        practice_id=pid,
        user_id=user_id,
        employee_code=payload.employee_code.strip().upper(),
        full_name=payload.full_name.strip(),
        email=payload.email.lower().strip(),
        job_title=payload.job_title.strip(),
        department=payload.department,
        hourly_rate=payload.hourly_rate,
        weekly_capacity_hours=payload.weekly_capacity_hours,
        status="active",
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    record_audit(db, user=current_user, action="CREATE_STAFF", entity_type="staff", entity_id=str(s.id), practice_id=pid)
    return s


@router.patch("/{staff_id}/live-status")
def update_live_team_status(
    staff_id: int,
    is_clocked_in: bool,
    current_task_label: Optional[str] = None,
    current_user: User = Depends(require_roles("admin", "practice", "staff")),
    db: Session = Depends(get_db),
):
    s = db.query(StaffDetail).filter(StaffDetail.id == staff_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Staff not found")
    resolve_practice_scope(current_user, s.practice_id)
    s.is_clocked_in = is_clocked_in
    if current_task_label is not None:
        s.current_task_label = current_task_label
    db.commit()
    return {"id": s.id, "is_clocked_in": s.is_clocked_in, "current_task_label": s.current_task_label}
