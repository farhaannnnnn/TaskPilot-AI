from datetime import date
from pathlib import Path
import sys
import tempfile

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Ensure backend root is importable regardless of pytest invocation cwd
BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.routes.tasks import get_extractor_service  # noqa: E402
from app.services.task_extractor import (  # noqa: E402
    TaskExtractionValidationError,
    TaskExtractorService,
    extract_json_payload,
    resolve_deadline,
    verify_deadline_against_source,
)


class StubOllamaService:
    """Deterministic stub for testing JSON extraction, repair retry, and error handling."""

    def __init__(self, responses: list[str]):
        self.responses = list(responses)
        self.calls = 0

    def chat_json(self, system_prompt: str, user_prompt: str) -> str:
        self.calls += 1
        if self.responses:
            return self.responses.pop(0)
        return '{"tasks": []}'


@pytest.fixture()
def test_client():
    """Provide a FastAPI TestClient wired to an isolated temporary SQLite database."""
    tmp_dir = tempfile.TemporaryDirectory()
    db_path = Path(tmp_dir.name) / "test_tasks.db"
    engine = create_engine(
        f"sqlite:///{db_path.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()
    engine.dispose()
    tmp_dir.cleanup()


def test_extract_json_payload_from_fences_and_prose():
    raw = 'Here is the extracted result:\n```json\n{"tasks": [{"title": "Review PR"}]}\n```\nDone.'
    parsed = extract_json_payload(raw)
    assert parsed == {"tasks": [{"title": "Review PR"}]}


def test_resolve_deadline_relative_and_ambiguous():
    ref = date(2026, 11, 26)  # Thursday
    assert resolve_deadline("2026-11-27", ref) == (date(2026, 11, 27), None)
    assert resolve_deadline("tomorrow", ref) == (date(2026, 11, 27), None)
    assert resolve_deadline("Friday", ref) == (date(2026, 11, 27), None)
    assert resolve_deadline("null", ref) == (None, None)

    ambiguous_date, note = resolve_deadline("next week", ref)
    assert ambiguous_date is None
    assert note == "next week"


def test_verify_deadline_against_source_corrects_weekday_and_blocks_vague_guess():
    ref = date(2026, 11, 26)  # Thursday
    # If LLM mistakenly returned 2026-12-03 (Thursday) for "by Friday", backend corrects to Friday 2026-11-27
    corrected, note = verify_deadline_against_source(
        date(2026, 12, 3),
        "Submit the AI assignment by Friday.",
        ref,
    )
    assert corrected == date(2026, 11, 27)
    assert note is None

    # If LLM guessed a date for explicitly vague "next week", suppress date and preserve note
    suppressed, vague_note = verify_deadline_against_source(
        date(2026, 12, 3),
        "Finish the slides next week.",
        ref,
    )
    assert suppressed is None
    assert vague_note == "next week"


def test_extractor_normalizes_assignees_deduplicates_and_preserves_ambiguous_dates():
    stub = StubOllamaService(
        [
            """{
              "tasks": [
                {
                  "title": "Submit AI assignment",
                  "description": "Upload final code.",
                  "assigned_to": "everyone",
                  "deadline": "2026-11-27",
                  "priority": "urgent",
                  "category": "assignment",
                  "source_text": "Submit AI assignment by Friday."
                },
                {
                  "title": "Submit AI assignment",
                  "description": "Duplicate entry.",
                  "assigned_to": "null",
                  "deadline": "2026-11-27",
                  "priority": "High",
                  "category": "Assignment",
                  "source_text": "Submit AI assignment by Friday."
                },
                {
                  "title": "Prepare slides",
                  "description": "Draft project deck.",
                  "assigned_to": "Sara",
                  "deadline": "next week",
                  "priority": "Low",
                  "category": "Project",
                  "source_text": "Sara should prepare slides next week."
                }
              ]
            }"""
        ]
    )
    extractor = TaskExtractorService(ollama_service=stub)
    tasks = extractor.extract_tasks("Sample input")

    assert len(tasks) == 2
    assert tasks[0].assigned_to is None
    assert tasks[0].priority == "High"
    assert tasks[0].category == "Assignment"
    assert tasks[0].deadline == date(2026, 11, 27)

    assert tasks[1].assigned_to == "Sara"
    assert tasks[1].deadline is None
    assert "next week" in tasks[1].description


def test_malformed_json_triggers_single_repair_and_succeeds():
    stub = StubOllamaService(
        [
            "NOT VALID JSON AT ALL {{{",
            '{"tasks": [{"title": "Fix bug", "description": "Patch auth check", "assigned_to": "Farhan", "deadline": null, "priority": "High", "category": "Work", "source_text": "Farhan fix the bug"}]}',
        ]
    )
    extractor = TaskExtractorService(ollama_service=stub)
    tasks = extractor.extract_tasks("Farhan fix the bug")
    assert stub.calls == 2
    assert len(tasks) == 1
    assert tasks[0].title == "Fix bug"


def test_malformed_json_after_retry_raises_and_saves_nothing(test_client):
    stub = StubOllamaService(
        [
            "invalid broken response",
            "still not valid json",
        ]
    )
    app.dependency_overrides[get_extractor_service] = lambda: TaskExtractorService(
        ollama_service=stub
    )

    resp = test_client.post("/api/tasks/extract", json={"message": "Do something tomorrow"})
    assert resp.status_code == 422
    assert "invalid structured task output" in resp.json()["detail"].lower()
    assert stub.calls == 2

    # Confirm zero corrupted records were saved in SQLite
    list_resp = test_client.get("/api/tasks")
    assert list_resp.status_code == 200
    assert list_resp.json() == []


def test_full_crud_and_validation_endpoints(test_client):
    stub = StubOllamaService(
        [
            """{
              "tasks": [
                {
                  "title": "Complete AI model",
                  "description": "Implement training script.",
                  "assigned_to": "Farhan",
                  "deadline": "2026-11-27",
                  "priority": "High",
                  "category": "Assignment",
                  "source_text": "Farhan, complete the model."
                }
              ]
            }"""
        ]
    )
    app.dependency_overrides[get_extractor_service] = lambda: TaskExtractorService(
        ollama_service=stub
    )

    # Reject blank message
    bad_req = test_client.post("/api/tasks/extract", json={"message": "   "})
    assert bad_req.status_code == 422

    # Extract & save
    extract_resp = test_client.post(
        "/api/tasks/extract",
        json={"message": "Farhan, complete the model by Friday."},
    )
    assert extract_resp.status_code == 200
    created_tasks = extract_resp.json()["tasks"]
    assert len(created_tasks) == 1
    task_id = created_tasks[0]["id"]
    assert created_tasks[0]["status"] == "Pending"

    # Get all & single
    all_tasks = test_client.get("/api/tasks").json()
    assert len(all_tasks) == 1
    single = test_client.get(f"/api/tasks/{task_id}")
    assert single.status_code == 200
    assert single.json()["assigned_to"] == "Farhan"

    # Update task details
    put_resp = test_client.put(
        f"/api/tasks/{task_id}",
        json={
            "title": "Complete AI model and evaluate",
            "description": "Implement training script and log metrics.",
            "assigned_to": "Farhan",
            "deadline": "2026-11-28",
            "priority": "Medium",
            "category": "Project",
        },
    )
    assert put_resp.status_code == 200
    assert put_resp.json()["title"] == "Complete AI model and evaluate"
    assert put_resp.json()["priority"] == "Medium"
    assert put_resp.json()["deadline"] == "2026-11-28"

    # Patch status -> Completed, then back to Pending
    patch_resp = test_client.patch(
        f"/api/tasks/{task_id}/status",
        json={"status": "Completed"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["status"] == "Completed"

    # Delete task
    del_resp = test_client.delete(f"/api/tasks/{task_id}")
    assert del_resp.status_code == 200
    assert test_client.get(f"/api/tasks/{task_id}").status_code == 404
