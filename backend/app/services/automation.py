import calendar
from datetime import date, timedelta

from sqlalchemy.orm import Session

from app.models.crm_models import AutomationExecution, AutomationSetting, HmrcDeadline, Notification, StaffDetail, Task, User


def _next_recurrence_date(due_date: date, rule: str) -> date | None:
    rule = (rule or "").lower().replace(" ", "_")
    if rule in {"daily", "day"}:
        return due_date + timedelta(days=1)
    if rule in {"weekly", "week"}:
        return due_date + timedelta(days=7)
    months = {"monthly": 1, "month": 1, "quarterly": 3, "quarter": 3, "annually": 12, "annual": 12, "yearly": 12, "year": 12}
    if rule not in months:
        return None
    month_index = due_date.month - 1 + months[rule]
    year = due_date.year + month_index // 12
    month = month_index % 12 + 1
    return date(year, month, min(due_date.day, calendar.monthrange(year, month)[1]))


def run_local_automation(db: Session, *, today: date | None = None, practice_id: int | None = None, all_practices: bool = True) -> dict:
    """Create idempotent, in-app reminders for deadlines and tasks.

    Delivery stays local: no SMTP, SMS, HMRC, or other provider is contacted.
    This function is safe to call from a scheduler or the admin endpoint.
    """
    today = today or date.today()
    created = 0
    skipped = 0
    rule_query = db.query(AutomationSetting).filter(AutomationSetting.is_enabled.is_(True))
    if not all_practices:
        rule_query = rule_query.filter(AutomationSetting.practice_id == practice_id)
    rules = rule_query.all()
    for rule in rules:
        kind = "deadline" if "deadline" in rule.rule_key.lower() or "tax" in rule.rule_key.lower() else "task"
        through = today + timedelta(days=max(0, min(rule.days_before or 0, 3650)))
        if kind == "deadline":
            entities = [("deadline", x.id, x.due_date, x.client_id, f"{x.tax_type} filing due", f"Due {x.due_date}") for x in db.query(HmrcDeadline).filter(HmrcDeadline.practice_id == rule.practice_id, HmrcDeadline.due_date.between(today, through), HmrcDeadline.filing_status != "filed").all()]
        else:
            entities = [("task", x.id, x.due_date, x.client_id, f"Task due: {x.title}", f"Due {x.due_date}") for x in db.query(Task).filter(Task.practice_id == rule.practice_id, Task.due_date.between(today, through), Task.task_status_label.notin_(["Completed", "Cancelled"])).all()]
        users = db.query(User).filter(User.practice_id == rule.practice_id, User.status == "active", User.role.in_(["practice", "staff"])).all()
        for entity_type, entity_id, due_date, client_id, title, message in entities:
            for user in users:
                existing = db.query(AutomationExecution.id).filter_by(practice_id=rule.practice_id, rule_key=rule.rule_key, entity_type=entity_type, entity_id=entity_id, user_id=user.id, run_date=today).first()
                if existing:
                    skipped += 1
                    continue
                notification = Notification(practice_id=rule.practice_id, user_id=user.id, title=title, message=message, category="deadline" if entity_type == "deadline" else "task")
                db.add(notification)
                db.flush()
                db.add(AutomationExecution(practice_id=rule.practice_id, rule_key=rule.rule_key, entity_type=entity_type, entity_id=entity_id, user_id=user.id, run_date=today, notification_id=notification.id, result="created"))
                created += 1

    recurring = db.query(Task).filter(Task.is_recurring.is_(True), Task.due_date.is_not(None), Task.due_date <= today).all()
    recurring_created = 0
    for parent in recurring:
        next_date = _next_recurrence_date(parent.due_date, parent.recurrence_rule or "")
        if next_date is None:
            continue
        if parent.not_on_weekends:
            if next_date.weekday() == 5:
                next_date += timedelta(days=2)
            elif next_date.weekday() == 6:
                next_date += timedelta(days=1)
        exists = db.query(Task.id).filter(Task.recurrence_parent_id == parent.id, Task.recurrence_period == next_date).first()
        if exists:
            continue
        generated = Task(
            practice_id=parent.practice_id,
            workflow_id=parent.workflow_id,
            client_id=parent.client_id,
            assigned_staff_id=parent.assigned_staff_id,
            title=parent.title,
            description=parent.description,
            task_status_label="Records Requested",
            priority=parent.priority,
            due_date=next_date,
            is_recurring=True,
            recurrence_rule=parent.recurrence_rule,
            not_on_weekends=parent.not_on_weekends,
            recurrence_parent_id=parent.id,
            recurrence_period=next_date,
        )
        db.add(generated)
        db.flush()
        if parent.assigned_staff_id:
            staff = db.query(StaffDetail).filter(StaffDetail.id == parent.assigned_staff_id).first()
            if staff and staff.user_id:
                db.add(Notification(practice_id=parent.practice_id, user_id=staff.user_id, title=f"Recurring task created: {parent.title}", message=f"New task due {next_date.isoformat()}", category="task"))
        recurring_created += 1
    db.commit()
    return {"run_date": today.isoformat(), "rules_checked": len(rules), "notifications_created": created, "duplicates_skipped": skipped, "recurring_tasks_created": recurring_created, "delivery": "local_in_app"}
