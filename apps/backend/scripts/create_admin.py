import asyncio
from getpass import getpass

from sqlalchemy import select
from app.database.connection import AsyncSessionLocal, engine
from app.models.rbac import User, Role
from app.core.security import hash_password


async def main():
    try:
        email = input("Admin email: ").strip().lower()
        full_name = input("Admin full name: ").strip()
        password = getpass("Admin password (minimum 12 characters): ")

        if len(password) < 12:
            print("Password must contain at least 12 characters.")
            return

        confirm = getpass("Confirm admin password: ")

        if password != confirm:
            print("Passwords do not match.")
            return

        async with AsyncSessionLocal() as db:
            result = await db.execute(
                select(User).where(User.email == email)
            )

            if result.scalar_one_or_none():
                print("Admin account already exists.")
                return

            result = await db.execute(
                select(Role).where(Role.name == "Admin")
            )
            admin_role = result.scalar_one_or_none()

            if admin_role is None:
                admin_role = Role(
                    name="Admin",
                    description="Practice administrator",
                    is_system=True,
                )
                db.add(admin_role)
                await db.flush()

            user = User(
                email=email,
                full_name=full_name,
                password_hash=hash_password(password),
                is_active=True,
                is_superuser=True,
            )

            user.roles.append(admin_role)
            db.add(user)
            await db.commit()

            print("Admin account created successfully.")

    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
