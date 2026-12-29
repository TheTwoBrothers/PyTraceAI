from datetime import datetime, timezone

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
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


class DiagnosisRecord(Base):

    __tablename__ = "diagnosis_records"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    request_id = Column(
        String(36),
        ForeignKey("exception_reports.request_id"),
        unique=True,
        nullable=False,
        index=True
    )

    diagnosis_data = Column(
        JSON,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )
class DiagnosisCache(Base):

    __tablename__ = "diagnosis_cache"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    signature = Column(
        String(64),
        unique=True,
        nullable=False,
        index=True
    )

    error_type = Column(
        String(200),
        nullable=False
    )

    source_request_id = Column(
        String(36),
        ForeignKey("exception_reports.request_id"),
        nullable=False
    )

    diagnosis_data = Column(
        JSON,
        nullable=False
    )

    hit_count = Column(
        Integer,
        default=0,
        nullable=False
    )

    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    last_hit_at = Column(
        DateTime(timezone=True),
        nullable=True
    )    