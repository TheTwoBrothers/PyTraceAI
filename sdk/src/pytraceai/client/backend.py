from urllib.parse import quote

import httpx

from .config import BackendConfig


class BackendClient:

    def __init__(self, config=None, transport=None):
        self.config = config or BackendConfig()

        self._client = httpx.Client(
            base_url=self.config.base_url.rstrip("/"),
            timeout=httpx.Timeout(
                self.config.timeout_seconds
            ),
            transport=transport,
            headers=(
                {"X-API-Key": self.config.api_key}
                if self.config.api_key else None
            )
        )

    def send_report(self, payload):
        response = self._client.post(
            self.config.endpoint,
            json=payload
        )

        response.raise_for_status()

        if not response.content:
            return {
                "status_code": response.status_code
            }

        return response.json()

    def diagnose(self, request_id):
        response = self._client.post(
            f"/api/v1/reports/{quote(request_id, safe='')}/diagnose",
            timeout=self.config.diagnosis_timeout
        )

        response.raise_for_status()

        return response.json()

    def close(self):
        self._client.close()
