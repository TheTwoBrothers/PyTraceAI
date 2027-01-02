import asyncio
import json

import pytest

from app.llm import LLMProvider
from app.schemas.analysis import DiagnosisResult
from app.services.diagnosis_engine import (
    DiagnosisEngine,
    DiagnosisEngineError
)


class FakeLLMProvider(LLMProvider):

    def __init__(self, response):
        self.response = response
        self.received_system_prompt = None
        self.received_user_prompt = None

    async def generate(self, system_prompt, user_prompt):
        self.received_system_prompt = system_prompt
        self.received_user_prompt = user_prompt
        return self.response


def valid_response():
    return json.dumps({
        "root_cause": "Division by zero.",
        "explanation": "The denominator is zero.",
        "suggested_fix": "Check the denominator before division.",
        "code_example": "if b != 0:\n    result = a / b",
        "confidence": "high",
        "needs_more_context": False,
        "limitations": []
    })


def sample_report():
    return {
        "execution_environment": "main_thread",
        "error": {
            "error_type": "ZeroDivisionError",
            "error_message": "division by zero"
        }
    }


def test_diagnosis_engine_returns_structured_result():
    provider = FakeLLMProvider(valid_response())
    engine = DiagnosisEngine(provider)

    result = asyncio.run(engine.diagnose(sample_report()))

    assert isinstance(result, DiagnosisResult)
    assert result.confidence == "high"
    assert result.root_cause == "Division by zero."
    assert result.needs_more_context is False


def test_engine_sends_report_to_provider():
    provider = FakeLLMProvider(valid_response())
    engine = DiagnosisEngine(provider)

    asyncio.run(engine.diagnose(sample_report()))

    assert provider.received_system_prompt
    assert "ZeroDivisionError" in provider.received_user_prompt
    assert "UNTRUSTED_REPORT_START" in provider.received_user_prompt
    assert "UNTRUSTED_REPORT_END" in provider.received_user_prompt


def test_engine_rejects_invalid_json():
    provider = FakeLLMProvider("This is not JSON")
    engine = DiagnosisEngine(provider)

    with pytest.raises(DiagnosisEngineError):
        asyncio.run(engine.diagnose(sample_report()))


def test_engine_rejects_invalid_confidence():
    response = json.loads(valid_response())
    response["confidence"] = "certain"

    provider = FakeLLMProvider(json.dumps(response))
    engine = DiagnosisEngine(provider)

    with pytest.raises(DiagnosisEngineError):
        asyncio.run(engine.diagnose(sample_report()))


def test_engine_handles_provider_failure():

    class BrokenProvider(LLMProvider):

        async def generate(self, system_prompt, user_prompt):
            raise RuntimeError("Provider unavailable")

    engine = DiagnosisEngine(BrokenProvider())

    with pytest.raises(DiagnosisEngineError):
        asyncio.run(engine.diagnose(sample_report()))


def test_engine_requires_provider():
    with pytest.raises(TypeError):
        DiagnosisEngine(None)
class FakeDocumentationRetriever:

    def __init__(self):
        self.received_query = None

    async def retrieve(self, query, top_k=5):
        self.received_query = query

        return [{
            "source_title": "Built-in Exceptions",
            "source_url": "https://docs.python.org/3.13/library/exceptions.html",
            "document": "ZeroDivisionError is raised when division or modulo by zero occurs.",
            "distance": 0.1
        }]


def test_engine_includes_retrieved_documentation():
    provider = FakeLLMProvider(valid_response())
    retriever = FakeDocumentationRetriever()

    engine = DiagnosisEngine(
        provider,
        retriever=retriever
    )

    asyncio.run(engine.diagnose(sample_report()))

    assert "ZeroDivisionError" in retriever.received_query
    assert "Built-in Exceptions" in provider.received_user_prompt
    assert "ZeroDivisionError is raised" in provider.received_user_prompt
    assert "https://docs.python.org/3.13/" in provider.received_user_prompt


def test_engine_continues_when_rag_fails():

    class BrokenRetriever:

        async def retrieve(self, query, top_k=5):
            raise RuntimeError("ChromaDB unavailable")

    provider = FakeLLMProvider(valid_response())

    engine = DiagnosisEngine(
        provider,
        retriever=BrokenRetriever()
    )

    result = asyncio.run(
        engine.diagnose(sample_report())
    )

    assert result.root_cause == "Division by zero."
    assert "ZeroDivisionError" in provider.received_user_prompt
    assert "RETRIEVED_DOCUMENTATION_START" not in provider.received_user_prompt


def test_engine_records_documentation_sources():
    engine = DiagnosisEngine(
        FakeLLMProvider(valid_response()),
        retriever=FakeDocumentationRetriever()
    )

    asyncio.run(engine.diagnose(sample_report()))

    assert engine.sources[0]["title"] == "Built-in Exceptions"
    assert engine.sources[0]["url"].startswith("https://docs.python.org/")
