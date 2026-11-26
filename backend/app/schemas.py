from datetime import date, datetime
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


PriorityLiteral = Literal["High", "Medium", "Low"]
CategoryLiteral = Literal[
    "Assignment",
    "Project",
    "Meeting",
    "Work",
    "Personal",
    "Other",
]
StatusLiteral = Literal["Pending", "Completed"]


class ExtractTasksRequest(BaseModel):
    """Request payload for AI task extraction."""

    message: str = Field(..., min_length=1, max_length=20000)

    @field_validator("message")
    @classmethod
    def validate_message_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message cannot be empty or whitespace only.")
        return cleaned


class ExtractedTaskItem(BaseModel):
    """Normalized task item produced by the extraction service."""

    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    assigned_to: Optional[str] = None
    deadline: Optional[date] = None
    priority: PriorityLiteral = "Medium"
    category: CategoryLiteral = "Other"
    source_text: str = Field(..., min_length=1)


class RawExtractedTaskItem(BaseModel):
    """Intermediate schema for raw LLM output prior to date & enum normalization."""

    title: str
    description: Optional[str] = None
    assigned_to: Optional[str] = None
    deadline: Optional[str] = None
    priority: Optional[str] = "Medium"
    category: Optional[str] = "Other"
    source_text: Optional[str] = None


class RawExtractedTasksPayload(BaseModel):
    """Top-level JSON structure expected from the LLM."""

    tasks: list[RawExtractedTaskItem]


class TaskResponse(BaseModel):
    """Serialized task object returned by API endpoints."""

    id: int
    title: str
    description: str
    assigned_to: Optional[str] = None
    deadline: Optional[date] = None
    priority: PriorityLiteral
    category: CategoryLiteral
    source_text: str
    status: StatusLiteral
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ExtractTasksResponse(BaseModel):
    """Response payload for POST /api/tasks/extract."""

    tasks: list[TaskResponse]


class TaskUpdateRequest(BaseModel):
    """Payload for updating an existing task via PUT /api/tasks/{task_id}."""

    title: str = Field(..., min_length=1, max_length=255)
    description: str = Field(..., min_length=1)
    assigned_to: Optional[str] = Field(default=None, max_length=120)
    deadline: Optional[date] = None
    priority: PriorityLiteral
    category: CategoryLiteral
    status: Optional[StatusLiteral] = None

    @field_validator("title", "description")
    @classmethod
    def strip_required_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty.")
        return cleaned

    @field_validator("assigned_to")
    @classmethod
    def normalize_optional_assignee(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None


class TaskStatusUpdateRequest(BaseModel):
    """Payload for updating task completion status via PATCH /api/tasks/{task_id}/status."""

    status: StatusLiteral


class DeleteTaskResponse(BaseModel):
    """Confirmation payload after deleting a task."""

    message: str
    id: int


class HealthResponse(BaseModel):
    """Backend health check response including Ollama reachability."""

    status: Literal["ok", "degraded"]
    database: Literal["connected", "error"]
    ollama_reachable: bool
    model: str
    model_available: bool
    timezone: str
    timestamp: datetime
    detail: Optional[str] = None
