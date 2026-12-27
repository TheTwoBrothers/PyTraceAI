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
            transport=transport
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

    def close(self):
        self._client.close()