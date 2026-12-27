
import asyncio
import sys
import threading

from pytraceai.hooks import ExceptionHookManager


def test_install_is_idempotent():

    previous_sys = sys.excepthook
    previous_thread = threading.excepthook

    manager = ExceptionHookManager()

    manager.install()

    installed_sys = sys.excepthook
    installed_thread = threading.excepthook

    manager.install()

    assert sys.excepthook is installed_sys
    assert threading.excepthook is installed_thread

    manager.uninstall()

    assert sys.excepthook is previous_sys
    assert threading.excepthook is previous_thread


def test_thread_exception_detection():

    events = []
    manager = ExceptionHookManager(on_exception=events.append)

    manager.install()

    def worker():
        raise ValueError("Thread test error")

    try:
        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()
    finally:
        manager.uninstall()

    assert len(events) == 1
    assert events[0]["execution_environment"] == "thread"
    assert events[0]["error"]["error_type"] == "ValueError"


def test_thread_exception_detection(monkeypatch):

    events = []
    original_calls = []

    def previous_hook(args):
        original_calls.append(args)

    monkeypatch.setattr(
        threading,
        "excepthook",
        previous_hook
    )

    manager = ExceptionHookManager(on_exception=events.append)

    manager.install()

    def worker():
        raise ValueError("Thread test error")

    try:
        thread = threading.Thread(target=worker)
        thread.start()
        thread.join()
    finally:
        manager.uninstall()

    assert len(events) == 1
    assert len(original_calls) == 1

    assert events[0]["execution_environment"] == "thread"
    assert events[0]["error"]["error_type"] == "ValueError"


def test_asyncio_hook_restoration():

    manager = ExceptionHookManager()
    manager.install()

    async def run():

        loop = asyncio.get_running_loop()

        original = loop.get_exception_handler()

        manager.install_asyncio(loop)

        installed = loop.get_exception_handler()

        assert installed is not original

        manager.install_asyncio(loop)

        assert loop.get_exception_handler() is installed

        manager.uninstall()

        assert loop.get_exception_handler() is original

    asyncio.run(run())
def test_callback_receives_sanitized_data():
    events = []
    manager = ExceptionHookManager(on_exception=events.append)

    manager.install()

    try:
        try:
            raise ValueError("api_key=fake-secret-value")
        except ValueError as exc:
            sys.excepthook(
                type(exc),
                exc,
                exc.__traceback__
            )
    finally:
        manager.uninstall()

    error_message = events[0]["error"]["error_message"]

    assert "fake-secret-value" not in error_message
    assert "[REDACTED]" in error_message