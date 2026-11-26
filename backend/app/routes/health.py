from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.schemas import HealthResponse
from app.services.ollama_service import OllamaService
from app.services.task_extractor import get_local_datetime


router = APIRouter(tags=["Health"])


@router.get("/api/health", response_model=HealthResponse, summary="Check backend and Ollama health")
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Verify database connectivity and check whether the local Ollama model is reachable."""
    settings = get_settings()
    local_dt, tz_label = get_local_datetime(settings)

    db_status = "connected"
    db_detail = None
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        db_status = "error"
        db_detail = f"Database error: {exc}"

    ollama = OllamaService(settings)
    ollama_reachable, model_available, ollama_detail = ollama.check_health()

    overall_status = (
        "ok"
        if db_status == "connected" and ollama_reachable and model_available
        else "degraded"
    )
    detail = db_detail or ollama_detail

    return HealthResponse(
        status=overall_status,
        database=db_status,
        ollama_reachable=ollama_reachable,
        model=settings.ollama_model,
        model_available=model_available,
        timezone=tz_label,
        timestamp=local_dt,
        detail=detail,
    )
