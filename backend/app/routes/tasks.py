from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app import crud
from app.database import get_db
from app.schemas import (
    CategoryLiteral,
    DeleteTaskResponse,
    ExtractTasksRequest,
    ExtractTasksResponse,
    PriorityLiteral,
    StatusLiteral,
    TaskResponse,
    TaskStatusUpdateRequest,
    TaskUpdateRequest,
)
from app.services.ollama_service import OllamaConnectionError, OllamaModelError
from app.services.task_extractor import (
    TaskExtractionValidationError,
    TaskExtractorService,
)


router = APIRouter(prefix="/api/tasks", tags=["Tasks"])


def get_extractor_service() -> TaskExtractorService:
    """Dependency provider for TaskExtractorService (overridable in tests)."""
    return TaskExtractorService()


@router.post(
    "/extract",
    response_model=ExtractTasksResponse,
    summary="Extract structured tasks from unstructured messages",
)
def extract_tasks(
    payload: ExtractTasksRequest,
    db: Session = Depends(get_db),
    extractor: TaskExtractorService = Depends(get_extractor_service),
) -> ExtractTasksResponse:
    """Send user message text to local Ollama, validate JSON output, and save tasks to SQLite."""
    try:
        extracted_items = extractor.extract_tasks(payload.message)
    except OllamaConnectionError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except OllamaModelError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(exc),
        ) from exc
    except TaskExtractionValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    saved_tasks = crud.create_tasks(db, extracted_items)
    return ExtractTasksResponse(
        tasks=[TaskResponse.model_validate(task) for task in saved_tasks]
    )


@router.get("", response_model=list[TaskResponse], summary="Get all saved tasks")
def list_tasks(
    task_status: Optional[StatusLiteral] = Query(default=None, alias="status"),
    priority: Optional[PriorityLiteral] = Query(default=None),
    category: Optional[CategoryLiteral] = Query(default=None),
    db: Session = Depends(get_db),
) -> list[TaskResponse]:
    """Return all saved tasks, optionally filtered by status, priority, or category."""
    tasks = crud.get_tasks(
        db,
        status=task_status,
        priority=priority,
        category=category,
    )
    return [TaskResponse.model_validate(task) for task in tasks]


@router.get("/{task_id}", response_model=TaskResponse, summary="Get a single task by ID")
def get_task(task_id: int, db: Session = Depends(get_db)) -> TaskResponse:
    """Return a single task by its numeric ID."""
    task = crud.get_task_by_id(db, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} was not found.",
        )
    return TaskResponse.model_validate(task)


@router.put("/{task_id}", response_model=TaskResponse, summary="Update a task")
def update_task(
    task_id: int,
    payload: TaskUpdateRequest,
    db: Session = Depends(get_db),
) -> TaskResponse:
    """Update editable fields of an existing task."""
    task = crud.get_task_by_id(db, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} was not found.",
        )
    updated = crud.update_task(db, task, payload)
    return TaskResponse.model_validate(updated)


@router.patch(
    "/{task_id}/status",
    response_model=TaskResponse,
    summary="Update task completion status",
)
def update_task_status(
    task_id: int,
    payload: TaskStatusUpdateRequest,
    db: Session = Depends(get_db),
) -> TaskResponse:
    """Mark a task as Pending or Completed."""
    task = crud.get_task_by_id(db, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} was not found.",
        )
    updated = crud.update_task_status(db, task, payload.status)
    return TaskResponse.model_validate(updated)


@router.delete(
    "/{task_id}",
    response_model=DeleteTaskResponse,
    summary="Delete a task",
)
def delete_task(task_id: int, db: Session = Depends(get_db)) -> DeleteTaskResponse:
    """Delete a task permanently from SQLite."""
    task = crud.get_task_by_id(db, task_id)
    if task is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Task with id {task_id} was not found.",
        )
    crud.delete_task(db, task)
    return DeleteTaskResponse(message="Task deleted successfully.", id=task_id)
