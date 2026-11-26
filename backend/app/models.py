from datetime import datetime, timezone
from sqlalchemy import Column, Date, DateTime, Integer, String, Text

from app.database import Base


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp for database audit columns."""
    return datetime.now(timezone.utc)


class Task(Base):
    """SQLAlchemy ORM model representing a persisted extracted task."""

    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    assigned_to = Column(String(120), nullable=True)
    deadline = Column(Date, nullable=True)
    priority = Column(String(20), nullable=False, default="Medium")
    category = Column(String(50), nullable=False, default="Other")
    source_text = Column(Text, nullable=False)
    status = Column(String(20), nullable=False, default="Pending", index=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )
