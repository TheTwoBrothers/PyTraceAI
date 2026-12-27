import json
import pytest

from pytraceai.extraction import CaptureConfig, extract_error
from pytraceai.privacy.payload import limit_payload_size


def test_default_capture_config():
    config = CaptureConfig()

    assert config.context_lines == 2
    assert config.include_locals is False
    assert config.max_payload_bytes == 65536
    assert config.max_recent_cells == 5


def test_invalid_capture_config():
    with pytest.raises(ValueError):
        CaptureConfig(context_lines=25)

    with pytest.raises(ValueError):
        CaptureConfig(max_variables=0)

    with pytest.raises(ValueError):
        CaptureConfig(max_payload_bytes=100)


def test_local_variable_extraction():
    def generate_error():
        password = "private-test-value"
        count = 42

        try:
            10 / 0
        except ZeroDivisionError as exc:
            return extract_error(
                type(exc),
                exc,
                exc.__traceback__,
                include_locals=True
            )

    result = generate_error()

    variables = result["failing_frame"]["local_variables"]

    assert variables["password"] == "private-test-value"
    assert variables["count"] == 42


def test_local_variables_disabled_by_default():
    try:
        10 / 0
    except ZeroDivisionError as exc:
        result = extract_error(
            type(exc),
            exc,
            exc.__traceback__
        )

    assert "local_variables" not in result["failing_frame"]


def test_payload_size_limit():
    payload = {
        "execution_environment": "main_thread",
        "error": {
            "error_type": "ValueError",
            "error_message": "x" * 50000
        }
    }

    result = limit_payload_size(payload, 1024)

    serialized = json.dumps(
        result,
        ensure_ascii=False
    ).encode("utf-8")

    assert len(serialized) <= 1024
    assert result["_payload_truncated"] is True