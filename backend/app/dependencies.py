from collections.abc import AsyncIterator

from fastapi import HTTPException

from .llm import (
    GeminiConfig,
    GeminiConfigurationError,
    GeminiLangChainProvider
)

from .services.diagnosis_engine import DiagnosisEngine
import logging

from .services.semantic_cache import SemanticDiagnosisCache


logger = logging.getLogger(__name__)

_semantic_cache = None


def get_semantic_cache():
    global _semantic_cache

    if _semantic_cache is None:
        try:
            _semantic_cache = SemanticDiagnosisCache()
        except Exception:
            logger.exception(
                "ChromaDB initialization failed. "
                "Semantic cache is unavailable."
            )
            return None

    return _semantic_cache

async def get_diagnosis_engine() -> AsyncIterator[DiagnosisEngine]:
    try:
        config = GeminiConfig.from_env()

        provider = GeminiLangChainProvider(config)

        engine = DiagnosisEngine(provider)

    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=503,
            detail="Gemini API is not configured."
        ) from exc

    try:
        yield engine

    finally:
        await engine.aclose()