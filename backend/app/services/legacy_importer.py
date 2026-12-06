import os
import re
from sqlalchemy.orm import Session

from app.models.crm_models import Client, ClientContact, ClientSectionRecord, EmailTemplate, Practice, ServiceItem, TaskStatus


def _parse_sql_tuples(insert_stmt: str) -> list[list[str]]:
    """Lightweight SQL VALUES tuple parser for MySQL mysqldump INSERT statements."""
    idx = insert_stmt.upper().find("VALUES")
    if idx == -1:
        return []
    body = insert_stmt[idx + 6 :].strip().rstrip(";")
    rows = []
    cur_row = []
    cur_val = []
    in_str = False
    escape = False
    depth = 0
    for ch in body:
        if escape:
            cur_val.append(ch)
            escape = False
            continue
        if ch == "\\" and in_str:
            escape = True
            continue
        if ch == "'":
            in_str = not in_str
            continue
        if not in_str:
            if ch == "(":
                if depth == 0:
                    cur_row = []
                    cur_val = []
                depth += 1
                continue
            if ch == ")":
                depth -= 1
                if depth == 0:
                    cur_row.append("".join(cur_val).strip())
                    rows.append(cur_row)
                    cur_val = []
                continue
            if ch == "," and depth == 1:
                cur_row.append("".join(cur_val).strip())
                cur_val = []
                continue
        if depth >= 1:
            cur_val.append(ch)
    return rows


def _legacy_columns(sql_text: str) -> dict[str, list[str]]:
    schemas: dict[str, list[str]] = {}
    for match in re.finditer(r"CREATE TABLE `([^`]+)`\s*\((.*?)\) ENGINE=", sql_text, re.IGNORECASE | re.DOTALL):
        table, body = match.groups()
        schemas[table] = re.findall(r"^\s*`([^`]+)`\s+", body, re.MULTILINE)
    return schemas


def _legacy_insert_batches(sql_text: str, schemas: dict[str, list[str]]):
    for match in re.finditer(r"INSERT INTO `([^`]+)`(?:\s*\(([^)]+)\))?\s+VALUES[^;]*;", sql_text, re.IGNORECASE | re.DOTALL):
        table, listed_columns = match.group(1), match.group(2)
        columns = re.findall(r"`([^`]+)`", listed_columns) if listed_columns else schemas.get(table, [])
        for values in _parse_sql_tuples(match.group(0)):
            if len(values) != len(columns):
                continue
            yield table, {key: (None if value == "NULL" else value) for key, value in zip(columns, values)}


def import_legacy_laravel_sql(db: Session) -> dict:
    sql_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "legacy_backup", "db_backup_clean.sql")
    if not os.path.exists(sql_path):
        return {"status": "missing_file", "message": "db_backup_clean.sql not found"}

    with open(sql_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()

    practice = db.query(Practice).filter(Practice.is_demo == False).first()  # noqa: E712
    if not practice:
        practice = Practice(
            name="3ES Practice Intelligence (Imported)",
            code="3ES-LEGACY",
            email="admin@practiceintelligence.co.uk",
            company_reg_no="07085187",
            status="active",
            is_demo=False,
        )
        db.add(practice)
        db.flush()

    counts = {"clients": 0, "services": 0, "task_statuses": 0, "email_templates": 0, "client_contacts": 0, "client_sections": 0}

    # 1. Import Clients
    m = re.search(r"INSERT INTO `clients`[^;]*;", text, re.IGNORECASE | re.DOTALL)
    if m:
        for row in _parse_sql_tuples(m.group(0)):
            if len(row) < 5:
                continue
            legacy_id = row[0]
            comp_name = (row[3] or "Legacy Client").strip()
            ctype = (row[4] or "private_limited_company").strip()
            if comp_name == "NULL" or not comp_name:
                continue
            code = f"LEG-{legacy_id}"
            if not db.query(Client).filter(Client.client_code == code).first():
                db.add(
                    Client(
                        practice_id=practice.id,
                        client_code=code,
                        company_name=comp_name[:250],
                        contact_name=comp_name[:120],
                        email=f"legacy.{legacy_id}@3es-imported.local",
                        client_type=ctype[:80],
                        status="active",
                        is_demo=False,
                    )
                )
                counts["clients"] += 1

    # 2. Import Services
    m = re.search(r"INSERT INTO `services`[^;]*;", text, re.IGNORECASE | re.DOTALL)
    if m:
        for row in _parse_sql_tuples(m.group(0)):
            if len(row) < 3:
                continue
            name, slug = row[1].strip(), row[2].strip()
            if name and name != "NULL" and not db.query(ServiceItem).filter(ServiceItem.slug == slug).first():
                db.add(ServiceItem(practice_id=practice.id, name=name[:140], slug=slug[:140], default_fee=500.0, is_demo=False))
                counts["services"] += 1

    # 3. Import Task Statuses
    m = re.search(r"INSERT INTO `task_status`[^;]*;", text, re.IGNORECASE | re.DOTALL)
    if m:
        for idx, row in enumerate(_parse_sql_tuples(m.group(0)), 1):
            if len(row) < 3:
                continue
            name = row[2].strip()
            if name and name != "NULL" and not db.query(TaskStatus).filter(TaskStatus.name == name).first():
                db.add(TaskStatus(practice_id=practice.id, name=name[:95], color="blue", sort_order=idx, is_demo=False))
                counts["task_statuses"] += 1

    # 4. Import Email Templates
    m = re.search(r"INSERT INTO `email_templates`[^;]*;", text, re.IGNORECASE | re.DOTALL)
    if m:
        for row in _parse_sql_tuples(m.group(0)):
            if len(row) < 5:
                continue
            cat, name, body = row[2].strip(), row[3].strip(), row[4].strip()
            if name and name != "NULL" and not db.query(EmailTemplate).filter(EmailTemplate.name == name).first():
                db.add(EmailTemplate(practice_id=practice.id, category=cat[:50], name=name[:140], subject=name[:240], body_html=body, is_demo=False))
                counts["email_templates"] += 1

    # Import client contact records and onboarding/statutory dossiers. The source
    # tables are retained as structured target records; external credentials are
    # not part of these client sections.
    section_tables = {
        "client_internal": "client_internal", "company_details": "company_details",
        "income_details": "income_details", "previous_accountants": "previous_accountant",
        "other_details": "other_details", "client_service_required": "service_required",
        "client_registration": "client_registration", "account_and_return": "account_and_return",
        "client_confirmation_statement": "confirmation_statement", "vat_details": "vat_details",
        "paye_details": "paye_details", "staff_tasks": "staff_tasks",
        "management_account": "management_account", "client_cis": "cis",
        "client_missng_data": "missing_data", "charity_account_and_return": "charity_account_and_return",
        "ct600_return": "ct600_return", "business_details": "business_details",
        "charity_details": "charity_details",
    }
    schemas = _legacy_columns(text)
    grouped: dict[tuple[int, str], list[dict]] = {}
    for table, row in _legacy_insert_batches(text, schemas):
        if table == "client_contacts":
            client_ref = row.get("client_id")
            if client_ref in (None, ""):
                continue
            legacy_client = db.query(Client).filter(Client.client_code == f"LEG-{client_ref}").first()
            if not legacy_client:
                continue
            first, last = row.get("first_name") or "", row.get("last_name") or ""
            full_name = f"{first} {last}".strip() or row.get("contact_name") or "Imported contact"
            source_id = str(row.get("id") or "")
            if not db.query(ClientContact).filter(ClientContact.client_id == legacy_client.id, ClientContact.full_name == full_name, ClientContact.email == row.get("email")).first():
                db.add(ClientContact(practice_id=practice.id, client_id=legacy_client.id, full_name=full_name[:200], role=str(row.get("position") or "Contact")[:100], email=row.get("email"), phone=row.get("phone") or row.get("telephone"), is_primary=str(row.get("is_main_contact") or "0") == "1", notes=f"Imported from Laravel contact {source_id}"))
                counts["client_contacts"] += 1
        section_key = section_tables.get(table)
        if section_key:
            client_ref = row.get("client_id")
            if client_ref in (None, ""):
                continue
            legacy_client = db.query(Client).filter(Client.client_code == f"LEG-{client_ref}").first()
            if not legacy_client:
                continue
            payload = {key: value for key, value in row.items() if key not in {"id", "client_id", "created_at", "updated_at", "deleted_at"}}
            payload["legacy_record_id"] = row.get("id")
            grouped.setdefault((legacy_client.id, section_key), []).append(payload)

    for (target_client_id, section_key), rows in grouped.items():
        if db.query(ClientSectionRecord).filter_by(client_id=target_client_id, section_key=section_key).first():
            continue
        client = db.query(Client).filter(Client.id == target_client_id).first()
        data = rows[0] if len(rows) == 1 else {"records": rows}
        db.add(ClientSectionRecord(practice_id=client.practice_id, client_id=client.id, section_key=section_key, data=data, status="complete"))
        counts["client_sections"] += 1

    db.commit()
    return {"status": "imported", "practice_id": practice.id, "imported_counts": counts}
