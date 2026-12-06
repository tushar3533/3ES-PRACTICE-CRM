from email.message import EmailMessage
import smtplib
from typing import Optional
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.crm_models import IntegrationSetting


def _get_smtp_config(db: Session, practice_id: int) -> dict:
    integ = (
        db.query(IntegrationSetting)
        .filter(
            IntegrationSetting.practice_id == practice_id,
            IntegrationSetting.provider == "smtp",
            IntegrationSetting.is_enabled == True,  # noqa: E712
        )
        .first()
    )
    if integ and isinstance(integ.config_json, dict) and integ.config_json.get("host"):
        cfg = integ.config_json
        return {
            "host": str(cfg.get("host", "")).strip(),
            "port": int(cfg.get("port", 587)),
            "user": str(cfg.get("user") or cfg.get("username") or "").strip(),
            "password": str(cfg.get("password") or "").replace(" ", "").strip(),
            "from_email": str(cfg.get("from_email") or cfg.get("user") or cfg.get("username") or "").strip(),
        }

    return {
        "host": settings.SMTP_HOST.strip(),
        "port": settings.SMTP_PORT,
        "user": settings.SMTP_USER.strip(),
        "password": settings.SMTP_PASSWORD.replace(" ", "").strip(),
        "from_email": (settings.SMTP_FROM or settings.SMTP_USER).strip(),
    }


def send_smtp_email(
    db: Session,
    *,
    practice_id: int,
    to_email: str,
    subject: str,
    body: str,
) -> tuple[bool, Optional[str]]:
    cfg = _get_smtp_config(db, practice_id)
    if not cfg["host"] or not cfg["user"] or not cfg["password"]:
        return False, None

    msg = EmailMessage()
    msg["From"] = cfg["from_email"] or cfg["user"]
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        if cfg["port"] == 465:
            with smtplib.SMTP_SSL(cfg["host"], cfg["port"], timeout=15) as server:
                server.login(cfg["user"], cfg["password"])
                server.send_message(msg)
        else:
            with smtplib.SMTP(cfg["host"], cfg["port"], timeout=15) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(cfg["user"], cfg["password"])
                server.send_message(msg)
        return True, None
    except Exception as exc:
        return False, str(exc)