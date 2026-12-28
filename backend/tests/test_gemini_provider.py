import asyncio
import app.llm.config as config_module
import pytest

from app.llm import (
    GeminiConfig,
    GeminiConfigurationError,
    GeminiLangChainProvider
)

from app.schemas.analysis import DiagnosisResult


class FakeStructuredModel:

    def __init__(self):
        self.messages = None

    async def ainvoke(self, messages):
        self.messages = messages

        return DiagnosisResult(
            root_cause="Division by zero.",
            explanation="The denominator is zero.",
            suggested_fix="Check the denominator.",
            code_example=None,
            confidence="high",
            needs_more_context=False,
            limitations=[]
        )


def test_gemini_config_from_environment(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "fake-key")
    monkeypatch.setenv(
        "PYTRACEAI_GEMINI_MODEL",
        "gemini-3.5-flash-lite"
    )

    config = GeminiConfig.from_env()

    assert config.api_key == "fake-key"
    assert config.model == "gemini-3.5-flash-lite"

def test_gemini_config_requires_api_key(monkeypatch):
    monkeypatch.setattr(
        config_module,
        "load_dotenv",
        lambda *args, **kwargs: None
    )

    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    with pytest.raises(GeminiConfigurationError):
        GeminiConfig.from_env()


def test_gemini_provider_returns_structured_json():
    fake_model = FakeStructuredModel()

    config = GeminiConfig(
        api_key="fake-key",
        model="gemini-3.5-flash-lite"
    )

    provider = GeminiLangChainProvider(
        config,
        structured_model=fake_model
    )

    result = asyncio.run(
        provider.generate(
            "System prompt",
            "User prompt"
        )
    )

    diagnosis = DiagnosisResult.model_validate_json(result)

    assert diagnosis.root_cause == "Division by zero."
    assert diagnosis.confidence == "high"
    assert fake_model.messages is not None


def test_gemini_provider_receives_system_and_user_messages():
    fake_model = FakeStructuredModel()

    provider = GeminiLangChainProvider(
        GeminiConfig(
            api_key="fake-key",
            model="gemini-3.5-flash-lite"
        ),
        structured_model=fake_model
    )

    asyncio.run(
        provider.generate(
            "System instructions",
            "Debug this exception"
        )
    )

    assert fake_model.messages[0][0] == "system"
    assert fake_model.messages[0][1] == "System instructions"
    assert fake_model.messages[1][0] == "human"
    assert fake_model.messages[1][1] == "Debug this exception"