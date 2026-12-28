from uuid import uuid4

from ..schemas.diagnosis import (
    DiagnosisRequest,
    DiagnosisResponse
)


def accept_report(report: DiagnosisRequest) -> DiagnosisResponse:
    return DiagnosisResponse(
        status="accepted",
        request_id=str(uuid4()),
        message=(
            "Exception report received. "
            "Diagnosis processing will be added in a later milestone."
        )
    )