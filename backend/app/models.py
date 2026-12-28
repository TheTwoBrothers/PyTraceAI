from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    Integer,
    JSON,
    String,
    Text
)

from .database import Base


class ExceptionReport(Base):

    __tablename__ = "exception_reports"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    request_id = Column(
        String(36),
        unique=True,
        index=True,
        nullable=False
    )

    execution_environment = Column(
        String(32),
        nullable=False
    )

    error_type = Column(
        String(200),
        nullable=False
    )

    error_message = Column(
        Text,
        nullable=False
    )

    report_data = Column(
        JSON,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )