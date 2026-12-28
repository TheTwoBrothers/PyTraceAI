from fastapi import APIRouter, status

from ...schemas.diagnosis import (
    DiagnosisRequest,
    DiagnosisResponse
)

from ...services.diagnosis_service import accept_report


router = APIRouter()


@router.post(
    "/diagnose",
    response_model=DiagnosisResponse,
    status_code=status.HTTP_202_ACCEPTED
)
def diagnose(report: DiagnosisRequest):
    return accept_report(report)