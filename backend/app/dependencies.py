from collections.abc import AsyncIterator
from .rag.retriever import DocumentationRetriever
from fastapi import HTTPException

from .llm import (
    GeminiConfig,
    GeminiConfigurationError,
    GeminiLangChainProvider
)

from .services.diagnosis_engine import DiagnosisEngine
import logging

from .services.semantic_cache import SemanticDiagnosisCache

_documentation_retriever = None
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

        engine = DiagnosisEngine(
    provider,
    retriever=get_documentation_retriever()
)

    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=503,
            detail="Gemini API is not configured."
        ) from exc

    try:
        yield engine

    finally:
        await engine.aclose()

def get_documentation_retriever():
    global _documentation_retriever

    if _documentation_retriever is None:
        try:
            _documentation_retriever = DocumentationRetriever()

        except Exception:
            logger.exception(
                "RAG initialization failed. "
                "Documentation retrieval is unavailable."
            )
            return None

    return _documentation_retriever        