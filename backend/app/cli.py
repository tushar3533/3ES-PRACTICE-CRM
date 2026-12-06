import argparse
import getpass
import json
import sys

from app.core.database import Base, SessionLocal, engine
from app.core.security import hash_password
from app.models.crm_models import User
from app.services.demo_seed import clear_demo_data, seed_demo_data
from app.services.automation import run_local_automation


def cmd_create_admin(args):
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if db.query(User).filter(User.role == "admin").first():
            print("Admin already exists.")
            return 1
        email = (args.email or input("Admin Email: ")).strip().lower()
        first_name = (args.name or input("First Name: ")).strip()
        password = args.password or getpass.getpass("Password (min 8 chars): ")
        u = User(practice_id=None, email=email, first_name=first_name, last_name="", password_hash=hash_password(password), role="admin", status="active")
        db.add(u)
        db.commit()
        print(f"Admin created: {u.email}")
        return 0
    finally:
        db.close()


def cmd_run_automation(_args):
    db = SessionLocal()
    try:
        print(json.dumps(run_local_automation(db), indent=2))
        return 0
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description="3ES CRM Management CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_admin = sub.add_parser("create-admin")
    p_admin.add_argument("--email", default=None)
    p_admin.add_argument("--name", default=None)
    p_admin.add_argument("--password", default=None)
    p_admin.set_defaults(func=cmd_create_admin)

    p_seed = sub.add_parser("seed-demo")
    p_seed.set_defaults(func=lambda _a: (Base.metadata.create_all(bind=engine), print(json.dumps(seed_demo_data(SessionLocal()), indent=2)), 0)[-1])

    p_clear = sub.add_parser("clear-demo")
    p_clear.set_defaults(func=lambda _a: (print(json.dumps(clear_demo_data(SessionLocal()), indent=2)), 0)[-1])

    p_automation = sub.add_parser("run-automation", help="Create due local in-app deadline and task reminders")
    p_automation.set_defaults(func=cmd_run_automation)

    args = parser.parse_args()
    sys.exit(args.func(args))


if __name__ == "__main__":
    main()
