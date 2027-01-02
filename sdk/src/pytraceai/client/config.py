from dataclasses import dataclass
from math import isfinite
from typing import Optional
from urllib.parse import urlsplit


@dataclass(frozen=True)
class BackendConfig:

    base_url: str = "http://127.0.0.1:8000"
    endpoint: str = "/api/v1/diagnose"
    timeout_seconds: float = 5.0
    queue_size: int = 100
    diagnosis_timeout: float = 90.0
    api_key: Optional[str] = None

    def __post_init__(self):
        if not isinstance(self.base_url, str):
            raise ValueError("base_url must be a string.")

        parsed = urlsplit(self.base_url)

        if (
            parsed.scheme not in ("http", "https")
            or not parsed.hostname
            or parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
        ):
            raise ValueError("Invalid backend URL.")

        if not isinstance(self.endpoint, str):
            raise ValueError("endpoint must be a string.")

        if (
            not self.endpoint.startswith("/")
            or self.endpoint.startswith("//")
            or "?" in self.endpoint
            or "#" in self.endpoint
        ):
            raise ValueError("Invalid API endpoint.")

        if (
            isinstance(self.timeout_seconds, bool)
            or not isinstance(self.timeout_seconds, (int, float))
            or not isfinite(self.timeout_seconds)
            or not 0 < self.timeout_seconds <= 30
        ):
            raise ValueError("timeout_seconds must be between 0 and 30.")

        if (
            type(self.queue_size) is not int
            or not 1 <= self.queue_size <= 10000
        ):
            raise ValueError("queue_size must be between 1 and 10000.")

        if (
            isinstance(self.diagnosis_timeout, bool)
            or not isinstance(self.diagnosis_timeout, (int, float))
            or not 0 < self.diagnosis_timeout <= 300
        ):
            raise ValueError("diagnosis_timeout must be between 0 and 300.")
