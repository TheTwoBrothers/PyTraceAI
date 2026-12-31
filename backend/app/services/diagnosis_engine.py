import logging

from pydantic import ValidationError

from ..llm import LLMProvider
from ..schemas.analysis import DiagnosisResult
from .prompt_builder import (
    SYSTEM_PROMPT,
    build_user_prompt,
    build_retrieval_query
)


logger = logging.getLogger(__name__)


class DiagnosisEngineError(Exception):
    pass


class DiagnosisEngine:

    def __init__(self, provider: LLMProvider, retriever=None):
        if not isinstance(provider, LLMProvider):
            raise TypeError(
                "provider must implement LLMProvider."
            )

        self.provider = provider
        self.retriever = retriever

    async def diagnose(self, report) -> DiagnosisResult:

        documentation = []

        if self.retriever is not None:
            try:
                query = build_retrieval_query(report)

                if query:
                    documentation = await self.retriever.retrieve(
                        query,
                        top_k=3
                    )

            except Exception:
                logger.exception(
                    "RAG retrieval failed. "
                    "Continuing diagnosis without documentation."
                )

        user_prompt = build_user_prompt(
            report,
            documentation
        )

        try:
            raw_response = await self.provider.generate(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=user_prompt
            )

        except Exception as exc:
            raise DiagnosisEngineError(
                "The LLM provider failed to generate a diagnosis."
            ) from exc

        if not isinstance(raw_response, str):
            raise DiagnosisEngineError(
                "The LLM provider returned a non-string response."
            )

        try:
            return DiagnosisResult.model_validate_json(
                raw_response
            )

        except ValidationError as exc:
            raise DiagnosisEngineError(
                "The LLM returned an invalid diagnosis response."
            ) from exc

    async def aclose(self):
        await self.provider.aclose()