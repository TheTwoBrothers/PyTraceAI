import json

import httpx
import pytest

from pytraceai.client import BackendConfig, BackendClient


def test_backend_config_defaults():
    config = BackendConfig()

    assert config.base_url == "http://127.0.0.1:8000"
    assert config.endpoint == "/api/v1/diagnose"
    assert config.timeout_seconds == 5.0


def test_invalid_backend_config():
    with pytest.raises(ValueError):
        BackendConfig(base_url="invalid-url")

    with pytest.raises(ValueError):
        BackendConfig(timeout_seconds=0)

    with pytest.raises(ValueError):
        BackendConfig(queue_size=0)


def test_backend_client_sends_report():
    received = {}

    def handler(request):
        received["url"] = str(request.url)
        received["payload"] = json.loads(request.content)

        return httpx.Response(
            202,
            json={"status": "accepted"}
        )

    transport = httpx.MockTransport(handler)

    config = BackendConfig(
        base_url="http://testserver"
    )

    client = BackendClient(
        config=config,
        transport=transport
    )

    try:
        result = client.send_report({
            "execution_environment": "main_thread",
            "error": {
                "error_type": "ValueError"
            }
        })
    finally:
        client.close()

    assert received["url"] == (
        "http://testserver/api/v1/diagnose"
    )

    assert received["payload"]["error"]["error_type"] == "ValueError"
    assert result["status"] == "accepted"


def test_backend_client_handles_http_error():
    transport = httpx.MockTransport(
        lambda request: httpx.Response(503)
    )

    client = BackendClient(
        config=BackendConfig(base_url="http://testserver"),
        transport=transport
    )

    try:
        with pytest.raises(httpx.HTTPStatusError):
            client.send_report({"error": "test"})
    finally:
        client.close()