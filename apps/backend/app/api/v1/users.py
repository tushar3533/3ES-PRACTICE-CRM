
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.models.rbac import User
from app.core.security import hash_password
from app.core.permissions import require_permission

router = APIRouter(prefix="/users", tags=["User Management"])


class UserCreate(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=12, max_length=128)


class UserUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    is_active: bool | None = None


@router.get("/")
async def list_users(
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_permission("users.view")),
):
    result = await db.execute(select(User).order_by(User.id))
    users = result.scalars().all()

    return [
        {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "is_active": user.is_active,
        }
        for user in users
    ]


@router.post("/", status_code=status.HTTP_201_CREATED)
async def create_user(
    data: UserCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_permission("users.create")),
):
    email = str(data.email).strip().lower()

    result = await db.execute(select(User).where(User.email == email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Email already exists")

    user = User(
        email=email,
        full_name=data.full_name.strip(),
        password_hash=hash_password(data.password),
        is_active=True,
        is_superuser=False,
    )

    db.add(user)
    await db.commit()
    await db.refresh(user)

    return {
        "message": "User created",
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
    }


@router.patch("/{user_id}")
async def update_user(
    user_id: int,
    data: UserUpdate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(require_permission("users.edit")),
):
    user = await db.get(User, user_id)

    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if user.is_superuser and data.is_active is False:
        raise HTTPException(status_code=403, detail="Cannot deactivate superuser")

    if data.full_name is not None:
        user.full_name = data.full_name.strip()

    if data.is_active is not None:
        user.is_active = data.is_active

    await db.commit()

    return {"message": "User updated", "user_id": user.id}
