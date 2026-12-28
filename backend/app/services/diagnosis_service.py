from uuid import uuid4

from sqlalchemy.orm import Session

from ..models import ExceptionReport
from ..schemas.diagnosis import (
    DiagnosisRequest,
    DiagnosisResponse
)


def accept_report(
    report: DiagnosisRequest,
    db: Session
) -> DiagnosisResponse:

    request_id = str(uuid4())

    record = ExceptionReport(
        request_id=request_id,
        execution_environment=report.execution_environment,
        error_type=report.error.error_type,
        error_message=report.error.error_message,
        report_data=report.model_dump(mode="json")
    )

    try:
        db.add(record)
        db.commit()
        db.refresh(record)

    except Exception:
        db.rollback()
        raise

    return DiagnosisResponse(
        status="accepted",
        request_id=request_id,
        message="Exception report saved successfully."
    )


def get_report(request_id: str, db: Session):
    return (
        db.query(ExceptionReport)
        .filter(ExceptionReport.request_id == request_id)
        .first()
    )