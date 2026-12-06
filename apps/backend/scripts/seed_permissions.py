import asyncio
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.database.connection import AsyncSessionLocal, engine
from app.models.rbac import Role, Permission

PERMISSIONS = {
    "users.view": "View CRM users",
    "users.create": "Create CRM users",
    "users.edit": "Edit CRM users",
    "users.delete": "Delete CRM users",
    "clients.view": "View clients",
    "clients.create": "Create clients",
    "clients.edit": "Edit clients",
    "clients.delete": "Delete clients",
    "documents.view": "View documents",
    "documents.upload": "Upload documents",
    "documents.delete": "Delete documents",
    "tasks.view": "View tasks",
    "tasks.create": "Create tasks",
    "tasks.edit": "Edit tasks",
    "invoices.view": "View invoices",
    "invoices.create": "Create invoices",
    "invoices.edit": "Edit invoices",
    "reports.view": "View reports",
    "settings.manage": "Manage practice settings",
}


async def main():
    try:
        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(Role)
                .options(selectinload(Role.permissions))
                .where(Role.name == "Admin")
            )
            admin_role = result.scalar_one_or_none()

            if admin_role is None:
                raise RuntimeError("Admin role not found.")

            existing_codes = {
                permission.code for permission in admin_role.permissions
            }

            for code, description in PERMISSIONS.items():
                result = await db.execute(
                    select(Permission).where(Permission.code == code)
                )
                permission = result.scalar_one_or_none()

                if permission is None:
                    permission = Permission(
                        code=code,
                        description=description,
                    )
                    db.add(permission)
                    await db.flush()

                if code not in existing_codes:
                    admin_role.permissions.append(permission)
                    existing_codes.add(code)

            await db.commit()

            print("SUCCESS: All 19 permissions created or verified.")
            print("SUCCESS: Permissions assigned to Admin role.")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
