from sqlalchemy.orm import Session
from app.core.security import hash_password
from app.models.crm_models import Client, Practice, StaffDetail, User


def ensure_demo_login_accounts(db: Session) -> None:
    """Idempotently ensure default Practice and demo role accounts exist on startup."""
    practice = db.query(Practice).first()
    if not practice:
        practice = Practice(
            name="3Es Accountants Ltd",
            code="3ES-UK",
            email="info@3esaccountants.co.uk",
        )
        db.add(practice)
        db.flush()

    specs = [
        ("admin@3es.co.uk", "Admin", "", "admin", "Admin@3ESCRM2026!", None),
        ("prac@3es.co.uk", "Practice", "Partner", "practice", "PartnerPassword123!", practice.id),
        ("amelia@3es.co.uk", "Amelia", "Clarke", "staff", "StaffPassword123!", practice.id),
        ("rajesh@canon.co.uk", "Rajesh", "Patel", "client", "ClientPassword123!", practice.id),
    ]

    users_by_email: dict[str, User] = {}
    for email, first_name, last_name, role, raw_pw, practice_id in specs:
        u = db.query(User).filter(User.email == email).first()
        if not u:
            u = User(
                email=email,
                first_name=first_name,
                last_name=last_name,
                role=role,
                practice_id=practice_id,
                password_hash=hash_password(raw_pw),
                status="active",
                is_demo=True,
            )
            db.add(u)
            db.flush()
        users_by_email[email] = u

    staff_user = users_by_email["amelia@3es.co.uk"]
    if not db.query(StaffDetail).filter(StaffDetail.user_id == staff_user.id).first():
        db.add(
            StaffDetail(
                practice_id=practice.id,
                user_id=staff_user.id,
                employee_code="STF-AMELIA",
                full_name="Amelia Clarke",
                email="amelia@3es.co.uk",
                job_title="Senior Accountant",
                department="Accounts & Tax",
            )
        )

    client_user = users_by_email["rajesh@canon.co.uk"]
    if not db.query(Client).filter(Client.portal_user_id == client_user.id).first():
        db.add(
            Client(
                practice_id=practice.id,
                portal_user_id=client_user.id,
                client_code="CL-CANON-01",
                company_name="CANON BUSINESS CENTRE SOS LIMITED",
                contact_name="Rajesh Patel",
                email="rajesh@canon.co.uk",
                is_portal_registered=True,
                status="active",
            )
        )

    db.commit()
