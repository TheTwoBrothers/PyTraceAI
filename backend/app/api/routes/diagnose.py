from datetime import datetime, timezone

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)

from sqlalchemy.orm import Session

from ...database import get_db
from ...dependencies import get_diagnosis_engine
from ...models import DiagnosisRecord

from ...schemas.diagnosis import (
    DiagnosisRequest,
    DiagnosisResponse,
    StoredReportResponse
)

from ...schemas.analysis import (
    DiagnosisResult,
    DiagnosisRunResponse
)

from ...services.diagnosis_service import (
    accept_report,
    get_report
)

from ...services.diagnosis_engine import (
    DiagnosisEngine,
    DiagnosisEngineError
)


router = APIRouter()


@router.post(
    "/diagnose",
    response_model=DiagnosisResponse,
    status_code=status.HTTP_202_ACCEPTED
)
def diagnose(
    report: DiagnosisRequest,
    db: Session = Depends(get_db)
):
    return accept_report(report, db)


@router.get(
    "/reports/{request_id}",
    response_model=StoredReportResponse
)
def retrieve_report(
    request_id: str,
    db: Session = Depends(get_db)
):
    report = get_report(request_id, db)

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Exception report not found."
        )

    return report


@router.post(
    "/reports/{request_id}/diagnose",
    response_model=DiagnosisRunResponse
)
async def run_diagnosis(
    request_id: str,
    db: Session = Depends(get_db),
    engine: DiagnosisEngine = Depends(get_diagnosis_engine)
):
    report = get_report(request_id, db)

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Exception report not found."
        )

    try:
        result = await engine.diagnose(report.report_data)

    except DiagnosisEngineError as exc:
        raise HTTPException(
            status_code=502,
            detail="Diagnosis generation failed."
        ) from exc

    record = (
        db.query(DiagnosisRecord)
        .filter(
            DiagnosisRecord.request_id == request_id
        )
        .first()
    )

    if record is None:
        record = DiagnosisRecord(
            request_id=request_id,
            diagnosis_data=result.model_dump(mode="json")
        )
        db.add(record)

    else:
        record.diagnosis_data = result.model_dump(mode="json")
        record.created_at = datetime.now(timezone.utc)

    try:
        db.commit()
        db.refresh(record)

    except Exception:
        db.rollback()
        raise

    return DiagnosisRunResponse(
        request_id=request_id,
        status="completed",
        diagnosis=result,
        created_at=record.created_at
    )


@router.get(
    "/reports/{request_id}/diagnosis",
    response_model=DiagnosisRunResponse
)
def retrieve_diagnosis(
    request_id: str,
    db: Session = Depends(get_db)
):
    record = (
        db.query(DiagnosisRecord)
        .filter(
            DiagnosisRecord.request_id == request_id
        )
        .first()
    )

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Diagnosis not found."
        )

    return DiagnosisRunResponse(
        request_id=record.request_id,
        status="completed",
        diagnosis=DiagnosisResult.model_validate(
            record.diagnosis_data
        ),
        created_at=record.created_at
    )