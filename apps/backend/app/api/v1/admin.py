from fastapi import APIRouter, Depends

from app.core.permissions import require_permission
from app.models.rbac import User

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/settings")
async def view_settings(
    user: User = Depends(require_permission("settings.manage")),
):
    return {
        "message": "Permission granted",
        "user": user.email,
        "required_permission": "settings.manage",
    }
