import os

from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv


class GeminiConfigurationError(Exception):
    pass


@dataclass(frozen=True)
class GeminiConfig:

    api_key: str = field(repr=False)
    model: str = "gemini-3.5-flash-lite"
    timeout_seconds: float = 45.0

    @classmethod
    def from_env(cls):
        backend_dir = Path(__file__).resolve().parents[2]
        load_dotenv(backend_dir / ".env")

        api_key = (
            os.getenv("GEMINI_API_KEY")
            or os.getenv("GOOGLE_API_KEY")
        )

        model = os.getenv(
    "PYTRACEAI_GEMINI_MODEL",
    "gemini-3.5-flash-lite"
)

        try:
            timeout = float(
                os.getenv("PYTRACEAI_GEMINI_TIMEOUT", "45")
            )
        except ValueError as exc:
            raise GeminiConfigurationError(
                "Gemini timeout must be numeric."
            ) from exc

        if not api_key:
            raise GeminiConfigurationError(
                "GEMINI_API_KEY is not configured."
            )

        if not model.strip():
            raise GeminiConfigurationError(
                "Gemini model is required."
            )

        if not 0 < timeout <= 180:
            raise GeminiConfigurationError(
                "Timeout must be between 0 and 180 seconds."
            )

        return cls(
            api_key=api_key,
            model=model,
            timeout_seconds=timeout
        )