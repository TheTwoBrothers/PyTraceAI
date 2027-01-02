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
    dump_diagnosis,
    get_cached_diagnosis,
    load_diagnosis,
    save_cached_diagnosis
)
from ...services.semantic_cache import SemanticDiagnosisCache


router = APIRouter()


def get_record(db, request_id):
    return (
        db.query(DiagnosisRecord)
        .filter(DiagnosisRecord.request_id == request_id)
        .first()
    )


def get_cached_entry(db, signature):
    return (
        db.query(DiagnosisCache)
        .filter(DiagnosisCache.signature == signature)
        .first()
    )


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
    entry = get_cached_diagnosis(db, signature)
    cache_source = "exact"

    if entry is None and semantic_cache is not None:
        entry = await semantic_cache.find_cached(report.report_data, db)
        cache_source = "semantic"

    if entry is not None:
        result, sources = load_diagnosis(entry.diagnosis_data)

    else:
        cache_source = "none"

        try:
            result = await engine.diagnose(report.report_data)

        except DiagnosisEngineError as exc:
            raise HTTPException(
                status_code=502,
                detail="Diagnosis generation failed."
            ) from exc

        sources = getattr(engine, "sources", [])

    if cache_source != "exact":
        saved = save_cached_diagnosis(
            db=db,
            signature=signature,
            error_type=report.error_type,
            request_id=request_id,
            diagnosis=result,
            sources=sources
        )

        if saved and semantic_cache is not None:
            await semantic_cache.index_cached(
                report.report_data,
                get_cached_entry(db, signature)
            )

    record = get_record(db, request_id)

    if record is None:
        record = DiagnosisRecord(request_id=request_id)
        db.add(record)

    record.diagnosis_data = dump_diagnosis(result, sources)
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
        cache_hit=cache_source != "none",
        cache_source=cache_source,
        sources=sources
    )


@router.get(
    "/reports/{request_id}/diagnosis",
    response_model=DiagnosisRunResponse
)
def retrieve_diagnosis(
    request_id: str,
    db: Session = Depends(get_db)
):
    record = get_record(db, request_id)

    if record is None:
        raise HTTPException(
            status_code=404,
            detail="Diagnosis not found."
        )

    result, sources = load_diagnosis(record.diagnosis_data)

    return DiagnosisRunResponse(
        request_id=record.request_id,
        diagnosis=result,
        created_at=record.created_at,
        sources=sources
    )
