from datetime import date, timedelta
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import record_audit, require_roles, resolve_practice_scope
from app.models.crm_models import Client, Practice, ServiceItem, StaffDetail, SubTask, Task, TaskNote, TaskStatus, User, Workflow, WorkflowBlueprintTask
from app.schemas.crm_schemas import TaskCreate, TaskUpdate, WorkflowCreate

router = APIRouter(tags=["Workflows & Tasks"])


class ServicePayload(BaseModel):
    name: str = Field(min_length=2, max_length=150)
    slug: str = Field(min_length=2, max_length=150, pattern="^[a-zA-Z0-9_-]+$")
    default_fee: float = Field(default=0, ge=0)


class WorkflowStepPayload(BaseModel):
    title: str = Field(min_length=2, max_length=255)
    description: Optional[str] = None
    due_offset_days: int = Field(default=0, ge=0, le=3650)
    priority: str = Field(default="medium", pattern="^(low|medium|high|urgent)$")
    subtasks: list[str] = Field(default_factory=list, max_length=100)
    sort_order: int = Field(default=0, ge=0)


class StartWorkflowPayload(BaseModel):
    client_id: int
    start_date: Optional[date] = None


def _service_out(service: ServiceItem) -> dict:
    return {column.name: getattr(service, column.name) for column in ServiceItem.__table__.columns}


def _recompute_workflow(db: Session, workflow_id: Optional[int]):
    if not workflow_id:
        return
    wf = db.query(Workflow).filter(Workflow.id == workflow_id).first()
    if not wf:
        return
    tasks = db.query(Task).filter(Task.workflow_id == workflow_id).all()
    if not tasks:
        return
    done = sum(1 for t in tasks if t.task_status_label.lower() in ("completed", "filed", "done"))
    wf.progress_pct = int(round((done / len(tasks)) * 100))
    wf.status = "completed" if wf.progress_pct == 100 else "active"
    db.commit()


def _workflow_for_user(db: Session, workflow_id: int, user: User) -> Workflow:
    query = db.query(Workflow).filter(Workflow.id == workflow_id)
    if user.role != "admin":
        query = query.filter(Workflow.practice_id == resolve_practice_scope(user))
    workflow = query.first()
    if not workflow:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return workflow


def _workflow_step_out(step: WorkflowBlueprintTask) -> dict:
    return {column.name: getattr(step, column.name) for column in WorkflowBlueprintTask.__table__.columns}


@router.get("/services")
def list_services(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    q = db.query(ServiceItem)
    if current_user.role != "admin":
        pid = resolve_practice_scope(current_user)
        q = q.filter((ServiceItem.practice_id == pid) | (ServiceItem.practice_id.is_(None)))
    return [_service_out(service) for service in q.order_by(ServiceItem.id.asc()).all()]


@router.post("/services", status_code=status.HTTP_201_CREATED)
def create_service(payload: ServicePayload, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    slug = payload.slug.strip().lower()
    if db.query(ServiceItem).filter(ServiceItem.practice_id == pid, ServiceItem.slug == slug).first():
        raise HTTPException(status_code=409, detail="A service with this code already exists")
    service = ServiceItem(practice_id=pid, name=payload.name.strip(), slug=slug, default_fee=payload.default_fee)
    db.add(service)
    db.commit()
    db.refresh(service)
    record_audit(db, user=current_user, action="CREATE_SERVICE", entity_type="service", entity_id=service.id, practice_id=pid)
    return _service_out(service)


@router.patch("/services/{service_id}")
def update_service(service_id: int, payload: ServicePayload, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    query = db.query(ServiceItem).filter(ServiceItem.id == service_id)
    if current_user.role != "admin":
        query = query.filter(ServiceItem.practice_id == resolve_practice_scope(current_user))
    service = query.first()
    if not service:
        raise HTTPException(status_code=404, detail="Service not found")
    service.name, service.slug, service.default_fee = payload.name.strip(), payload.slug.strip().lower(), payload.default_fee
    db.commit()
    db.refresh(service)
    return _service_out(service)


@router.get("/task-statuses")
def list_task_statuses(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    return db.query(TaskStatus).order_by(TaskStatus.sort_order.asc()).all()


@router.post("/task-statuses", status_code=status.HTTP_201_CREATED)
def create_task_status(
    name: str,
    color: str = "blue",
    current_user: User = Depends(require_roles("admin", "practice")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user)
    ts = TaskStatus(practice_id=pid, name=name.strip(), color=color, sort_order=10)
    db.add(ts)
    db.commit()
    db.refresh(ts)
    return ts


@router.get("/workflows")
def list_workflows(current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user)
    q = db.query(Workflow)
    if pid is not None:
        q = q.filter(Workflow.practice_id == pid)
    return q.order_by(Workflow.id.desc()).all()


@router.post("/workflows", status_code=status.HTTP_201_CREATED)
def create_workflow(payload: WorkflowCreate, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user, payload.practice_id)
    if pid is None:
        first_p = db.query(Practice).first()
        if not first_p:
            raise HTTPException(status_code=400, detail="Create a practice first")
        pid = first_p.id
    if payload.client_id is not None and not db.query(Client).filter(Client.id == payload.client_id, Client.practice_id == pid).first():
        raise HTTPException(status_code=404, detail="Client not found")
    wf = Workflow(
        practice_id=pid,
        client_id=payload.client_id,
        service_name=payload.service_name,
        name=payload.name.strip(),
        target_days=payload.target_days,
        due_date=payload.due_date,
    )
    db.add(wf)
    db.commit()
    db.refresh(wf)
    record_audit(db, user=current_user, action="CREATE_WORKFLOW", entity_type="workflow", entity_id=str(wf.id), practice_id=pid)
    return {column.name: getattr(wf, column.name) for column in Workflow.__table__.columns}


@router.get("/workflows/{workflow_id}/steps")
def list_workflow_steps(workflow_id: int, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    workflow = _workflow_for_user(db, workflow_id, current_user)
    return [_workflow_step_out(row) for row in db.query(WorkflowBlueprintTask).filter_by(workflow_id=workflow.id).order_by(WorkflowBlueprintTask.sort_order, WorkflowBlueprintTask.id).all()]


@router.post("/workflows/{workflow_id}/steps", status_code=status.HTTP_201_CREATED)
def create_workflow_step(workflow_id: int, payload: WorkflowStepPayload, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    workflow = _workflow_for_user(db, workflow_id, current_user)
    if workflow.client_id is not None:
        raise HTTPException(status_code=409, detail="Workflow steps can only be edited on a template")
    row = WorkflowBlueprintTask(workflow_id=workflow.id, **payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return _workflow_step_out(row)


@router.patch("/workflows/{workflow_id}/steps/{step_id}")
def update_workflow_step(workflow_id: int, step_id: int, payload: WorkflowStepPayload, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    workflow = _workflow_for_user(db, workflow_id, current_user)
    row = db.query(WorkflowBlueprintTask).filter_by(id=step_id, workflow_id=workflow.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Workflow step not found")
    for key, value in payload.model_dump().items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return _workflow_step_out(row)


@router.delete("/workflows/{workflow_id}/steps/{step_id}")
def delete_workflow_step(workflow_id: int, step_id: int, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    workflow = _workflow_for_user(db, workflow_id, current_user)
    row = db.query(WorkflowBlueprintTask).filter_by(id=step_id, workflow_id=workflow.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Workflow step not found")
    db.delete(row)
    db.commit()
    return {"deleted": True, "id": step_id}


@router.post("/workflows/{workflow_id}/start", status_code=status.HTTP_201_CREATED)
def start_workflow_for_client(workflow_id: int, payload: StartWorkflowPayload, current_user: User = Depends(require_roles("admin", "practice")), db: Session = Depends(get_db)):
    template = _workflow_for_user(db, workflow_id, current_user)
    client = db.query(Client).filter(Client.id == payload.client_id, Client.practice_id == template.practice_id).first()
    if not client:
        raise HTTPException(status_code=404, detail="Client not found")
    start = payload.start_date or date.today()
    instance = Workflow(practice_id=template.practice_id, client_id=client.id, service_name=template.service_name, name=template.name, target_days=template.target_days, due_date=start + timedelta(days=template.target_days), status="active", progress_pct=0)
    db.add(instance)
    db.flush()
    steps = db.query(WorkflowBlueprintTask).filter_by(workflow_id=template.id).order_by(WorkflowBlueprintTask.sort_order, WorkflowBlueprintTask.id).all()
    created = []
    for step in steps:
        task = Task(practice_id=template.practice_id, workflow_id=instance.id, client_id=client.id, title=step.title, description=step.description, task_status_label="Records Requested", priority=step.priority, due_date=start + timedelta(days=step.due_offset_days))
        db.add(task)
        db.flush()
        for subtask_title in step.subtasks:
            if subtask_title.strip():
                db.add(SubTask(task_id=task.id, title=subtask_title.strip()))
        created.append(task)
    db.commit()
    db.refresh(instance)
    record_audit(db, user=current_user, action="START_WORKFLOW", entity_type="workflow", entity_id=instance.id, practice_id=instance.practice_id)
    return {"workflow": {column.name: getattr(instance, column.name) for column in Workflow.__table__.columns}, "tasks": [{column.name: getattr(task, column.name) for column in Task.__table__.columns} for task in created]}


@router.get("/tasks")
def list_tasks(
    recurring_only: bool = Query(False),
    bookmarked_only: bool = Query(False),
    status_label: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    current_user: User = Depends(require_roles("admin", "practice", "staff")),
    db: Session = Depends(get_db),
):
    pid = resolve_practice_scope(current_user)
    q = db.query(Task)
    if pid is not None:
        q = q.filter(Task.practice_id == pid)
    if recurring_only:
        q = q.filter(Task.is_recurring == True)  # noqa: E712
    if bookmarked_only:
        q = q.filter(Task.is_bookmarked == True)  # noqa: E712
    if status_label:
        q = q.filter(Task.task_status_label == status_label)
    if search:
        q = q.filter(Task.title.ilike(f"%{search.strip()}%"))
    return q.order_by(Task.id.desc()).all()


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    pid = resolve_practice_scope(current_user, payload.practice_id)
    if pid is None:
        first_p = db.query(Practice).first()
        if not first_p:
            raise HTTPException(status_code=400, detail="Create a practice first")
        pid = first_p.id
    if payload.client_id is not None and not db.query(Client).filter(Client.id == payload.client_id, Client.practice_id == pid).first():
        raise HTTPException(status_code=404, detail="Client not found")
    if payload.workflow_id is not None and not db.query(Workflow).filter(Workflow.id == payload.workflow_id, Workflow.practice_id == pid).first():
        raise HTTPException(status_code=404, detail="Workflow not found")
    if payload.assigned_staff_id is not None and not db.query(StaffDetail).filter(StaffDetail.id == payload.assigned_staff_id, StaffDetail.practice_id == pid).first():
        raise HTTPException(status_code=404, detail="Staff member not found")
    t = Task(
        practice_id=pid,
        workflow_id=payload.workflow_id,
        client_id=payload.client_id,
        assigned_staff_id=payload.assigned_staff_id,
        title=payload.title.strip(),
        description=payload.description,
        task_status_label=payload.task_status_label,
        priority=payload.priority,
        due_date=payload.due_date,
        is_recurring=payload.is_recurring,
        recurrence_rule=payload.recurrence_rule,
        not_on_weekends=payload.not_on_weekends,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    _recompute_workflow(db, t.workflow_id)
    record_audit(db, user=current_user, action="CREATE_TASK", entity_type="task", entity_id=str(t.id), practice_id=pid)
    return {column.name: getattr(t, column.name) for column in Task.__table__.columns}


@router.patch("/tasks/{task_id}")
def update_task(task_id: int, payload: TaskUpdate, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Task not found")
    resolve_practice_scope(current_user, t.practice_id)
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("assigned_staff_id") is not None and not db.query(StaffDetail).filter(StaffDetail.id == updates["assigned_staff_id"], StaffDetail.practice_id == t.practice_id).first():
        raise HTTPException(status_code=404, detail="Staff member not found")
    for k, v in updates.items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    _recompute_workflow(db, t.workflow_id)
    return t


@router.get("/tasks/{task_id}/details")
def get_task_details(task_id: int, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Task not found")
    resolve_practice_scope(current_user, t.practice_id)
    subs = db.query(SubTask).filter(SubTask.task_id == task_id).all()
    notes = db.query(TaskNote).filter(TaskNote.task_id == task_id).order_by(TaskNote.id.desc()).all()
    return {
        "task": t,
        "subtasks": [{"id": s.id, "title": s.title, "is_completed": s.is_completed} for s in subs],
        "notes": [{"id": n.id, "author_name": n.author_name, "note_text": n.note_text, "created_at": n.created_at.isoformat()} for n in notes],
    }


@router.post("/tasks/{task_id}/subtasks", status_code=status.HTTP_201_CREATED)
def add_subtask(task_id: int, title: str, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Task not found")
    resolve_practice_scope(current_user, t.practice_id)
    st = SubTask(task_id=task_id, title=title.strip(), is_completed=False)
    db.add(st); db.commit(); db.refresh(st)
    return st


@router.patch("/subtasks/{subtask_id}")
def toggle_subtask(subtask_id: int, is_completed: bool, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    st = db.query(SubTask).filter(SubTask.id == subtask_id).first()
    if not st:
        raise HTTPException(status_code=404, detail="SubTask not found")
    st.is_completed = is_completed
    db.commit()
    return st


@router.post("/tasks/{task_id}/notes", status_code=status.HTTP_201_CREATED)
def add_task_note(task_id: int, note_text: str, current_user: User = Depends(require_roles("admin", "practice", "staff")), db: Session = Depends(get_db)):
    t = db.query(Task).filter(Task.id == task_id).first()
    if not t:
        raise HTTPException(status_code=404, detail="Task not found")
    resolve_practice_scope(current_user, t.practice_id)
    n = TaskNote(task_id=task_id, author_name=f"{current_user.first_name} {current_user.last_name}".strip(), note_text=note_text.strip())
    db.add(n); db.commit(); db.refresh(n)
    return n
