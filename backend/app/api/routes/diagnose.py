from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status
)

from sqlalchemy.orm import Session

from ...database import get_db
from ...schemas.diagnosis import (
    DiagnosisRequest,
    DiagnosisResponse,
    StoredReportResponse
)

from ...services.diagnosis_service import (
    accept_report,
    get_report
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
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Exception report not found."
        )

    return report