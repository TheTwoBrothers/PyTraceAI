import asyncio
import sys
import pytest
import pytraceai

from pytraceai.extraction import CaptureConfig
def test_start_and_stop():
    pytraceai.stop()

    previous_hook = sys.excepthook

    try:
        pytraceai.start(capture_ipython=False)

        installed_hook = sys.excepthook

        assert installed_hook is not previous_hook

        pytraceai.start(capture_ipython=False)

        assert sys.excepthook is installed_hook

    finally:
        pytraceai.stop()

    assert sys.excepthook is previous_hook


def test_install_asyncio_requires_start():
    pytraceai.stop()

    with pytest.raises(RuntimeError):
        pytraceai.install_asyncio()


def test_public_asyncio_integration():
    pytraceai.stop()

    async def run():
        loop = asyncio.get_running_loop()
        previous_handler = loop.get_exception_handler()

        try:
            pytraceai.start(capture_ipython=False)

            installed_handler = loop.get_exception_handler()

            assert installed_handler is not previous_handler

            pytraceai.install_asyncio()

            assert loop.get_exception_handler() is installed_handler

        finally:
            pytraceai.stop()

        assert loop.get_exception_handler() is previous_handler

    asyncio.run(run())
def test_public_ask_mode_uses_default_terminal_consent():
    pytraceai.stop()

    try:
        pytraceai.start(
            capture_ipython=False,
            privacy_mode="ask"
        )

        assert pytraceai._manager is not None

    finally:
        pytraceai.stop()    
def test_public_api_applies_capture_config():
    events = []
    password = "private-test-password"

    pytraceai.stop()

    config = CaptureConfig(
        context_lines=0,
        include_locals=True
    )

    pytraceai.start(
        on_exception=events.append,
        capture_ipython=False,
        capture_config=config
    )

    try:
        try:
            raise ValueError("Capture configuration test")
        except ValueError as exc:
            sys.excepthook(
                type(exc),
                exc,
                exc.__traceback__
            )
    finally:
        pytraceai.stop()

    error = events[0]["error"]
    frame = error["failing_frame"]

    assert "local_variables" in frame
    assert frame["local_variables"]["password"] == "[REDACTED]"
    assert len(frame["code_context"]) == 1

def test_public_api_queues_backend_report(monkeypatch):
    submitted = []

    class FakeReporter:

        def __init__(self, config, **callbacks):
            self.config = config

        def submit(self, payload):
            submitted.append(payload)
            return True

        def close(self, timeout=1.0):
            pass

    monkeypatch.setattr(
        pytraceai,
        "BackendReporter",
        FakeReporter
    )

    pytraceai.stop()

    pytraceai.start(
        capture_ipython=False,
        backend_url="http://127.0.0.1:8000"
    )

    try:
        try:
            raise ValueError("Backend integration test")
        except ValueError as exc:
            sys.excepthook(
                type(exc),
                exc,
                exc.__traceback__
            )
    finally:
        pytraceai.stop()

    assert len(submitted) == 1
    assert (
        submitted[0]["error"]["error_type"]
        == "ValueError"
    )
