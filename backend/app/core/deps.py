from typing import Optional
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import decode_access_token
from app.models.crm_models import AuditLog, Client, StaffDetail, User

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    payload = decode_access_token(credentials.credentials)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.status != "active":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User inactive or not found")
    return user


def require_roles(*allowed_roles: str):
    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Role '{current_user.role}' not authorized")
        return current_user

    return _checker


def resolve_practice_scope(current_user: User, requested_practice_id: Optional[int] = None) -> Optional[int]:
    if current_user.role == "admin":
        return requested_practice_id
    if current_user.practice_id is None:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User not assigned to a practice")
    if requested_practice_id is not None and requested_practice_id != current_user.practice_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-practice access denied")
    return current_user.practice_id


def get_client_for_portal_user(db: Session, current_user: User) -> Optional[Client]:
    return db.query(Client).filter(Client.portal_user_id == current_user.id).first() if current_user.role == "client" else None


def get_staff_for_user(db: Session, current_user: User) -> Optional[StaffDetail]:
    return db.query(StaffDetail).filter(StaffDetail.user_id == current_user.id).first()


def record_audit(db: Session, *, user: Optional[User], action: str, entity_type: str, entity_id: Optional[str] = None, details: Optional[str] = None, practice_id: Optional[int] = None) -> None:
    db.add(
        AuditLog(
            practice_id=practice_id if practice_id is not None else (user.practice_id if user else None),
            user_id=user.id if user else None,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            details=details,
        )
    )
    db.commit()
