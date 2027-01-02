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
        self.sources = []

    async def diagnose(self, report) -> DiagnosisResult:

        documentation = []

        if self.retriever is not None:
            try:
                query = build_retrieval_query(report)

                if query:
                    documentation = await self.retriever.retrieve(query)

            except Exception:
                logger.exception(
                    "RAG retrieval failed. "
                    "Continuing diagnosis without documentation."
                )

        self.sources = [
            {
                "title": item.get("source_title"),
                "url": item["source_url"],
                # Skip the "Documentation / Source" header added at ingestion.
                "excerpt": item.get("document", "").split("\n\n", 1)[-1][:300]
            }
            for item in documentation
            if item.get("source_url")
        ]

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
            logger.exception("LLM request failed.")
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
