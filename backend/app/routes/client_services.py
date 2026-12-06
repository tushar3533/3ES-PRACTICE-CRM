from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import record_audit, require_roles, resolve_practice_scope
from app.models.crm_models import Client, ClientServiceAllocation, ServiceItem, StaffDetail, User

router = APIRouter(prefix="/clients", tags=["Client services and allocation"])


class AllocationPayload(BaseModel):
    service_id: int
    assigned_staff_id: Optional[int] = None
    fee: float = Field(default=0, ge=0)
    frequency: str = Field(default="annual", pattern="^(one_off|monthly|quarterly|annual|ad_hoc)$")
    is_enabled: bool = True
    target_days: Optional[int] = Field(default=None, ge=0, le=3650)
    notes: Optional[str] = None


def _get_client(db: Session, client_id: int, user: User) -> Client:
    query = db.query(Client).filter(Client.id == client_id)
    if user.role == "admin":
        pass
    else:
        query = query.filter(Client.practice_id == resolve_practice_scope(user))
    client = query.first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


def _allocation_out(db: Session, row: ClientServiceAllocation) -> dict:
    service = db.query(ServiceItem).filter(ServiceItem.id == row.service_id).first()
    staff = db.query(StaffDetail).filter(StaffDetail.id == row.assigned_staff_id).first() if row.assigned_staff_id else None
    return {"id": row.id, "client_id": row.client_id, "service_id": row.service_id, "service_name": service.name if service else "Unknown service", "fee": row.fee, "frequency": row.frequency, "is_enabled": row.is_enabled, "assigned_staff_id": row.assigned_staff_id, "assigned_staff_name": staff.full_name if staff else None, "target_days": row.target_days, "notes": row.notes, "created_at": row.created_at}


@router.get("/{client_id}/services")
def list_client_services(client_id: int, include_disabled: bool = False, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    client = _get_client(db, client_id, current_user)
    query = db.query(ClientServiceAllocation).filter(ClientServiceAllocation.client_id == client.id)
    if not include_disabled:
        query = query.filter(ClientServiceAllocation.is_enabled.is_(True))
    return [_allocation_out(db, row) for row in query.order_by(ClientServiceAllocation.id).all()]


@router.post("/{client_id}/services", status_code=status.HTTP_201_CREATED)
def allocate_client_service(client_id: int, payload: AllocationPayload, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    client = _get_client(db, client_id, current_user)
    service = db.query(ServiceItem).filter(ServiceItem.id == payload.service_id).first()
    if not service or (service.practice_id is not None and service.practice_id != client.practice_id):
        raise HTTPException(status_code=404, detail="Service not found")
    if db.query(ClientServiceAllocation).filter_by(client_id=client.id, service_id=service.id).first():
        raise HTTPException(status_code=409, detail="Service is already allocated to this client")
    if payload.assigned_staff_id and not db.query(StaffDetail).filter_by(id=payload.assigned_staff_id, practice_id=client.practice_id).first():
        raise HTTPException(status_code=422, detail="Staff member must belong to the client's practice")
    row = ClientServiceAllocation(practice_id=client.practice_id, client_id=client.id, **payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    record_audit(db, user=current_user, action="ALLOCATE_CLIENT_SERVICE", entity_type="client_service", entity_id=row.id, practice_id=client.practice_id)
    return _allocation_out(db, row)


@router.patch("/services/allocations/{allocation_id}")
def update_client_service(allocation_id: int, payload: AllocationPayload, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    query = db.query(ClientServiceAllocation).filter(ClientServiceAllocation.id == allocation_id)
    if current_user.role != "admin":
        query = query.filter(ClientServiceAllocation.practice_id == resolve_practice_scope(current_user))
    row = query.first()
    if not row:
        raise HTTPException(status_code=404, detail="Service allocation not found")
    if payload.service_id != row.service_id and db.query(ClientServiceAllocation).filter_by(client_id=row.client_id, service_id=payload.service_id).first():
        raise HTTPException(status_code=409, detail="Service is already allocated to this client")
    service = db.query(ServiceItem).filter(ServiceItem.id == payload.service_id).first()
    if not service or (service.practice_id is not None and service.practice_id != row.practice_id):
        raise HTTPException(status_code=404, detail="Service not found")
    if payload.assigned_staff_id and not db.query(StaffDetail).filter_by(id=payload.assigned_staff_id, practice_id=row.practice_id).first():
        raise HTTPException(status_code=422, detail="Staff member must belong to the client's practice")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return _allocation_out(db, row)


@router.delete("/services/allocations/{allocation_id}")
def delete_client_service(allocation_id: int, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    query = db.query(ClientServiceAllocation).filter(ClientServiceAllocation.id == allocation_id)
    if current_user.role != "admin":
        query = query.filter(ClientServiceAllocation.practice_id == resolve_practice_scope(current_user))
    row = query.first()
    if not row:
        raise HTTPException(status_code=404, detail="Service allocation not found")
    db.delete(row)
    db.commit()
    return {"deleted": True, "id": allocation_id}
