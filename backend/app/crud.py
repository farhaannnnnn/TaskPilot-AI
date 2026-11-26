from typing import Optional
from sqlalchemy.orm import Session

from app.models import Task
from app.schemas import ExtractedTaskItem, StatusLiteral, TaskUpdateRequest


def create_tasks(db: Session, items: list[ExtractedTaskItem]) -> list[Task]:
    """Persist a batch of validated extracted tasks atomically in SQLite."""
    if not items:
        return []

    created: list[Task] = []
    for item in items:
        task = Task(
            title=item.title,
            description=item.description,
            assigned_to=item.assigned_to,
            deadline=item.deadline,
            priority=item.priority,
            category=item.category,
            source_text=item.source_text,
            status="Pending",
        )
        db.add(task)
        created.append(task)

    db.commit()
    for task in created:
        db.refresh(task)
    return created


def get_tasks(
    db: Session,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
) -> list[Task]:
    """Return tasks ordered newest-first with optional status, priority, and category filters."""
    query = db.query(Task)
    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == priority)
    if category:
        query = query.filter(Task.category == category)
    return query.order_by(Task.created_at.desc(), Task.id.asc()).all()


def get_task_by_id(db: Session, task_id: int) -> Optional[Task]:
    """Retrieve a single task by primary key."""
    return db.query(Task).filter(Task.id == task_id).first()


def update_task(db: Session, task: Task, payload: TaskUpdateRequest) -> Task:
    """Apply user edits to an existing task and commit."""
    task.title = payload.title
    task.description = payload.description
    task.assigned_to = payload.assigned_to
    task.deadline = payload.deadline
    task.priority = payload.priority
    task.category = payload.category
    if payload.status is not None:
        task.status = payload.status

    db.commit()
    db.refresh(task)
    return task


def update_task_status(db: Session, task: Task, status: StatusLiteral) -> Task:
    """Update only the completion status of a task."""
    task.status = status
    db.commit()
    db.refresh(task)
    return task


def delete_task(db: Session, task: Task) -> None:
    """Delete a task permanently from the database."""
    db.delete(task)
    db.commit()
