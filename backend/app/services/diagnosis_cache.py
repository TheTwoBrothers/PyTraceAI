import hashlib
import json
import re

from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from ..models import DiagnosisCache
from ..schemas.analysis import DiagnosisResult


def _normalize_text(value):
    return re.sub(r"\s+", " ", value).strip().casefold()


def _normalize_code(value):
    value = value.replace("\r\n", "\n").replace("\r", "\n")

    return "\n".join(
        line.rstrip()
        for line in value.splitlines()
    ).strip()


def build_cache_signature(report):
    if not isinstance(report, dict):
        return None

    error = report.get("error")

    if not isinstance(error, dict):
        return None

    frame = error.get("failing_frame")

    if not isinstance(frame, dict):
        return None

    error_type = error.get("error_type")
    error_message = error.get("error_message")
    code_line = frame.get("code_line")
    function_name = frame.get("function_name")

    if not all(
        isinstance(value, str) and value.strip()
        for value in (
            error_type,
            error_message,
            code_line,
            function_name
        )
    ):
        return None

    context = frame.get("code_context", [])

    if not isinstance(context, list):
        context = []

    context_lines = []

    for item in context[:10]:
        if isinstance(item, dict):
            code = item.get("code")

            if isinstance(code, str):
                context_lines.append(_normalize_code(code))

    signature_data = {
        "error_type": error_type.strip(),
        "error_message": _normalize_text(error_message),
        "function_name": function_name.strip(),
        "code_line": _normalize_code(code_line),
        "code_context": context_lines
    }

    serialized = json.dumps(
        signature_data,
        sort_keys=True,
        ensure_ascii=False,
        separators=(",", ":")
    )

    return hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()


def get_cached_diagnosis(db: Session, signature):
    if not signature:
        return None

    entry = (
        db.query(DiagnosisCache)
        .filter(DiagnosisCache.signature == signature)
        .first()
    )

    if entry is None:
        return None

    entry.hit_count += 1
    entry.last_hit_at = datetime.now(timezone.utc)

    db.commit()

    return entry


def dump_diagnosis(diagnosis: DiagnosisResult, sources):
    return {**diagnosis.model_dump(mode="json"), "sources": sources}


def load_diagnosis(data):
    data = dict(data)
    sources = data.pop("sources", [])

    return DiagnosisResult.model_validate(data), sources


def save_cached_diagnosis(
    db: Session,
    signature,
    error_type,
    request_id,
    diagnosis: DiagnosisResult,
    sources=()
):
    if not signature:
        return False

    # Cache only reliable diagnoses.
    if diagnosis.confidence != "high":
        return False

    if diagnosis.needs_more_context:
        return False

    existing = (
        db.query(DiagnosisCache)
        .filter(DiagnosisCache.signature == signature)
        .first()
    )

    if existing is not None:
        return False

    entry = DiagnosisCache(
        signature=signature,
        error_type=error_type,
        source_request_id=request_id,
        diagnosis_data=dump_diagnosis(diagnosis, list(sources))
    )

    db.add(entry)

    try:
        db.commit()
        db.refresh(entry)
        return True

    except IntegrityError:
        db.rollback()
        return False
    
