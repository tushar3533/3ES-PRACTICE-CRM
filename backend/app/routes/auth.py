from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user, record_audit
from app.core.security import create_access_token, hash_password, verify_password
from app.models.crm_models import User
from app.schemas.crm_schemas import BootstrapRequest, LoginRequest, TokenResponse, UserOut

router = APIRouter(prefix="/auth", tags=["Authentication"])


def _user_out(u: User) -> UserOut:
    return UserOut.model_validate(u) if hasattr(UserOut, "model_validate") else UserOut.from_orm(u)


@router.get("/bootstrap-status")
def bootstrap_status(db: Session = Depends(get_db)):
    admin_exists = db.query(User).filter(User.role == "admin").first() is not None
    return {
        "needs_bootstrap": not admin_exists,
        "requires_setup_token": bool(settings.BOOTSTRAP_SETUP_TOKEN),
    }


@router.post("/bootstrap", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def bootstrap_admin(payload: BootstrapRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.role == "admin").first() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Admin already exists. Bootstrap is locked.")
    if settings.BOOTSTRAP_SETUP_TOKEN and payload.setup_token != settings.BOOTSTRAP_SETUP_TOKEN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid setup token.")

    email = payload.email.lower().strip()
    if db.query(User).filter(User.email == email).first():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Email already registered")

    admin = User(
        practice_id=None,
        email=email,
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        password_hash=hash_password(payload.password),
        role="admin",
        status="active",
        is_demo=False,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    record_audit(db, user=admin, action="BOOTSTRAP_ADMIN", entity_type="user", entity_id=str(admin.id))
    token = create_access_token(str(admin.id), {"role": admin.role, "practice_id": admin.practice_id})
    return TokenResponse(access_token=token, user=_user_out(admin))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == payload.email.lower().strip()).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    if user.status != "active":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account disabled")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(user)
    record_audit(db, user=user, action="LOGIN", entity_type="user", entity_id=str(user.id))
    token = create_access_token(str(user.id), {"role": user.role, "practice_id": user.practice_id})
    return TokenResponse(access_token=token, user=_user_out(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    record_audit(db, user=current_user, action="LOGOUT", entity_type="user", entity_id=str(current_user.id))
    return {"message": "Logged out"}
