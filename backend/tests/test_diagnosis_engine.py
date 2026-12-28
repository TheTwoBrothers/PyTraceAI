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