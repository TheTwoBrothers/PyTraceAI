import logging
from collections.abc import AsyncIterator
from functools import cache

from fastapi import HTTPException

from .llm import (
    GeminiConfig,
    GeminiConfigurationError,
    GeminiLangChainProvider
)
from .rag.retriever import DocumentationRetriever
from .services.diagnosis_engine import DiagnosisEngine
from .services.semantic_cache import SemanticDiagnosisCache
from .vectorstore import SentenceTransformerEmbedder


logger = logging.getLogger(__name__)


# One embedder, so the model is loaded into memory only once.
@cache
def get_embedder():
    return SentenceTransformerEmbedder()


@cache
def _semantic_cache():
    return SemanticDiagnosisCache(embedder=get_embedder())


@cache
def _documentation_retriever():
    return DocumentationRetriever(embedder=get_embedder())


def get_semantic_cache():
    try:
        return _semantic_cache()
    except Exception:
        logger.exception("ChromaDB failed. Semantic cache is unavailable.")
        return None


def get_documentation_retriever():
    try:
        return _documentation_retriever()
    except Exception:
        logger.exception("RAG failed. Documentation retrieval is unavailable.")
        return None


async def get_diagnosis_engine() -> AsyncIterator[DiagnosisEngine]:
    try:
        provider = GeminiLangChainProvider(GeminiConfig.from_env())

    except GeminiConfigurationError as exc:
        raise HTTPException(
            status_code=503,
            detail="Gemini API is not configured."
        ) from exc

    engine = DiagnosisEngine(
        provider,
        retriever=get_documentation_retriever()
    )

    try:
        yield engine

    finally:
        await engine.aclose()
