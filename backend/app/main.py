from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import init_db
from app.routes.health import router as health_router
from app.routes.tasks import router as tasks_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Initialize SQLite tables on application startup."""
    init_db()
    yield


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()

    application = FastAPI(
        title=settings.app_name,
        description=(
            "AI-powered task extraction and management API using a local Ollama LLM "
            "(Qwen2.5:3B) and SQLite persistence."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health_router)
    application.include_router(tasks_router)

    @application.get("/", tags=["Root"])
    def root():
        return {
            "service": settings.app_name,
            "docs": "/docs",
            "health": "/api/health",
        }

    return application


app = create_app()
