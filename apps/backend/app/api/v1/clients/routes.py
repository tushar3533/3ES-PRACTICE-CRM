from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.models.clients import Client
from app.models.rbac import User
from app.schemas.clients.client import ClientCreate, ClientUpdate
from app.core.permissions import require_permission

router = APIRouter(prefix="/clients", tags=["Clients"])

def serialize(c: Client):
    return {
        "id": str(c.id),
        "name": c.name,
        "tradingName": c.trading_name or c.name,
        "entityType": c.entity_type,
        "companyNumber": c.company_number,
        "yearEnd": c.year_end or "Not set",
        "manager": c.manager or "Unassigned",
        "office": c.office or "Not set",
        "sector": c.sector or "General",
        "risk": c.risk,
        "status": c.status,
        "email": c.email or "",
        "phone": c.phone or "",
    }

@router.get("/")
async def list_clients(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_permission("clients.view")),
):
    result = await db.execute(
        select(Client).where(Client.is_archived == False).order_by(Client.name)
    )
    return [serialize(c) for c in result.scalars().all()]

@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_client(
    data: ClientCreate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_permission("clients.create")),
):
    c = Client(
        name=data.name.strip(),
        trading_name=data.tradingName,
        entity_type=data.entityType,
        company_number=data.companyNumber,
        year_end=data.yearEnd,
        manager=data.manager,
        office=data.office,
        sector=data.sector,
        risk=data.risk,
        status=data.status,
        email=data.email,
        phone=data.phone,
    )
    db.add(c)
    await db.commit()
    await db.refresh(c)
    return serialize(c)

@router.patch("/{client_id}")
async def update_client(
    client_id: int,
    data: ClientUpdate,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_permission("clients.edit")),
):
    c = await db.get(Client, client_id)
    if not c or c.is_archived:
        raise HTTPException(status_code=404, detail="Client not found")

    fields = {
        "name": "name",
        "tradingName": "trading_name",
        "entityType": "entity_type",
        "companyNumber": "company_number",
        "yearEnd": "year_end",
        "manager": "manager",
        "office": "office",
        "sector": "sector",
        "risk": "risk",
        "status": "status",
        "email": "email",
        "phone": "phone",
    }
    for incoming, column in fields.items():
        value = getattr(data, incoming)
        if value is not None:
            setattr(c, column, value.strip() if isinstance(value, str) else value)

    await db.commit()
    await db.refresh(c)
    return serialize(c)

@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
async def archive_client(
    client_id: int,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(require_permission("clients.delete")),
):
    c = await db.get(Client, client_id)
    if not c or c.is_archived:
        raise HTTPException(status_code=404, detail="Client not found")
    c.is_archived = True
    await db.commit()
