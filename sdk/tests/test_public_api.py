import asyncio
import sys
import pytest
import pytraceai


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
