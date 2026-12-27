import pytest
import json
from pytraceai.privacy import (
    PrivacyController,
    REDACTED
)

from io import StringIO

from rich.console import Console
from rich.prompt import Confirm

from pytraceai.privacy import RichTerminalConsent
def sample_payload():
    return {
        "error": {
            "error_message": "password=private-value"
        }
    }


def test_redact_mode_sends_sanitized_payload():
    events = []

    controller = PrivacyController(mode="redact")

    result = controller.handle(sample_payload(), events.append)

    assert result is True
    assert len(events) == 1
    assert "private-value" not in events[0]["error"]["error_message"]
    assert REDACTED in events[0]["error"]["error_message"]


def test_ask_mode_sends_after_approval():
    events = []
    previews = []

    def approve(payload):
        previews.append(payload)
        return True

    controller = PrivacyController(
        mode="ask",
        consent_callback=approve
    )

    result = controller.handle(sample_payload(), events.append)

    assert result is True
    assert len(previews) == 1
    assert len(events) == 1
    assert events[0] == previews[0]
    assert "private-value" not in str(previews[0])


def test_ask_mode_blocks_when_rejected():
    events = []

    controller = PrivacyController(
        mode="ask",
        consent_callback=lambda payload: False
    )

    result = controller.handle(sample_payload(), events.append)

    assert result is False
    assert events == []


def test_ask_mode_fails_closed_when_callback_raises():
    events = []

    def broken_consent(payload):
        raise RuntimeError("Consent UI failed")

    controller = PrivacyController(
        mode="ask",
        consent_callback=broken_consent
    )

    result = controller.handle(sample_payload(), events.append)

    assert result is False
    assert events == []


def test_local_mode_never_calls_external_callback(capsys):
    events = []

    controller = PrivacyController(mode="local")

    result = controller.handle(sample_payload(), events.append)

    captured = capsys.readouterr()

    assert result is False
    assert events == []
    assert "[PyTraceAI]" in captured.err
    assert "private-value" not in captured.err
    assert REDACTED in captured.err


def test_invalid_mode_is_rejected():
    with pytest.raises(ValueError):
        PrivacyController(mode="unknown")


def test_ask_mode_uses_rich_terminal_by_default():
    controller = PrivacyController(mode="ask")

    assert isinstance(
        controller.consent_callback,
        RichTerminalConsent
    )


def test_rich_preview_displays_only_redacted_data(monkeypatch):
    output = StringIO()
    console = Console(file=output, force_terminal=False)

    def approve(prompt, default=False, console=None):
        assert default is False
        return True

    monkeypatch.setattr(Confirm, "ask", approve)

    consent = RichTerminalConsent(console=console)

    result = consent({
        "error": {
            "error_message": "password=private-value"
        }
    })

    rendered = output.getvalue()

    assert result is True
    assert "private-value" not in rendered
    assert "[REDACTED]" in rendered
    assert "Privacy Preview" in rendered
def test_privacy_controller_enforces_payload_limit():
    events = []

    controller = PrivacyController(
        mode="redact",
        max_payload_bytes=1024
    )

    payload = {
        "error": {
            "error_message": "x" * 50000
        }
    }

    controller.handle(payload, events.append)

    serialized = json.dumps(
        events[0],
        ensure_ascii=False
    ).encode("utf-8")

    assert len(serialized) <= 1024
    assert events[0]["_payload_truncated"] is True    
