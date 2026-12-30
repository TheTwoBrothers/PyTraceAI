from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ...database import get_db
from ...dependencies import (
    get_diagnosis_engine,
    get_semantic_cache
)
from ...models import DiagnosisRecord, DiagnosisCache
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
from ...services.diagnosis_cache import (
    build_cache_signature,
    get_cached_diagnosis,
    save_cached_diagnosis
)
from ...services.semantic_cache import SemanticDiagnosisCache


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
    engine: DiagnosisEngine = Depends(get_diagnosis_engine),
    semantic_cache: SemanticDiagnosisCache | None = Depends(
        get_semantic_cache
    )
):
    report = get_report(request_id, db)

    if report is None:
        raise HTTPException(
            status_code=404,
            detail="Exception report not found."
        )

    signature = build_cache_signature(report.report_data)

    exact_entry = get_cached_diagnosis(db, signature)

    cache_hit = False
    cache_source = "none"

    if exact_entry is not None:
        result = DiagnosisResult.model_validate(
            exact_entry.diagnosis_data
        )

        cache_hit = True
        cache_source = "exact"

    else:
        semantic_entry = None

        if semantic_cache is not None:
            semantic_entry = await semantic_cache.find_cached(
                report.report_data,
                db
            )

        if semantic_entry is not None:
            result = DiagnosisResult.model_validate(
                semantic_entry.diagnosis_data
            )

            cache_hit = True
            cache_source = "semantic"

            # Save the diagnosis under this report's exact signature too.
            save_cached_diagnosis(
                db=db,
                signature=signature,
                error_type=report.error_type,
                request_id=request_id,
                diagnosis=result
            )

        else:
            try:
                result = await engine.diagnose(
                    report.report_data
                )

            except DiagnosisEngineError as exc:
                raise HTTPException(
                    status_code=502,
                    detail="Diagnosis generation failed."
                ) from exc

            save_cached_diagnosis(
                db=db,
                signature=signature,
                error_type=report.error_type,
                request_id=request_id,
                diagnosis=result
            )

    # Index this diagnosis for future semantic searches.
    if semantic_cache is not None and signature is not None:
        entry = (
            db.query(DiagnosisCache)
            .filter(DiagnosisCache.signature == signature)
            .first()
        )

        if entry is not None:
            await semantic_cache.index_cached(
                report.report_data,
                entry
            )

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
        created_at=record.created_at,
        cache_hit=cache_hit,
        cache_source=cache_source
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