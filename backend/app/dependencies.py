from collections.abc import AsyncIterator

from fastapi import HTTPException

from .llm import (
    GeminiConfig,
    GeminiConfigurationError,
    GeminiLangChainProvider
)

from .services.diagnosis_engine import DiagnosisEngine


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