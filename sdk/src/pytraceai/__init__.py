import asyncio

from .hooks import ExceptionHookManager, IPythonHook
from .privacy import PrivacyController
from .extraction import CaptureConfig
from .client import BackendConfig, BackendReporter

__version__ = "0.1.0"

_manager = None
_ipython_hook = None
_backend_reporter = None


def start(
    on_exception=None,
    capture_ipython=True,
    privacy_mode="redact",
    consent_callback=None,
    capture_config=None,
    backend_url=None,
    backend_timeout=5.0,
    backend_queue_size=100
):
    global _manager, _ipython_hook, _backend_reporter

    if _manager is not None:
        return

    capture_config = capture_config or CaptureConfig()

    if not isinstance(capture_config, CaptureConfig):
        raise TypeError(
            "capture_config must be a CaptureConfig instance."
        )

    privacy_controller = PrivacyController(
        mode=privacy_mode,
        consent_callback=consent_callback,
        max_payload_bytes=capture_config.max_payload_bytes
    )

    reporter = None
    report_callback = on_exception

    if backend_url is not None:
        backend_config = BackendConfig(
            base_url=backend_url,
            timeout_seconds=backend_timeout,
            queue_size=backend_queue_size
        )

        reporter = BackendReporter(config=backend_config)

        def report_callback(payload):
            reporter.submit(payload)

            if on_exception is not None:
                on_exception(payload)

    manager = ExceptionHookManager(
        on_exception=report_callback,
        privacy_controller=privacy_controller,
        capture_config=capture_config
    )

    ipython_hook = None

    try:
        manager.install()

        try:
            loop = asyncio.get_running_loop()
            manager.install_asyncio(loop)
        except RuntimeError:
            pass

        if capture_ipython:
            try:
                from IPython import get_ipython
                shell = get_ipython()
            except ImportError:
                shell = None

            if shell is not None:
                ipython_hook = IPythonHook(
                    shell=shell,
                    on_exception=report_callback,
                    privacy_controller=privacy_controller,
                    capture_config=capture_config
                )

                ipython_hook.install()

    except Exception:
        if ipython_hook is not None:
            ipython_hook.uninstall()

        manager.uninstall()

        if reporter is not None:
            reporter.close()

        raise

    _manager = manager
    _ipython_hook = ipython_hook
    _backend_reporter = reporter


def install_asyncio(loop=None):
    if _manager is None:
        raise RuntimeError("Call pytraceai.start() first.")

    _manager.install_asyncio(loop)


def stop():
    global _manager, _ipython_hook, _backend_reporter

    manager = _manager
    ipython_hook = _ipython_hook
    reporter = _backend_reporter

    _manager = None
    _ipython_hook = None
    _backend_reporter = None

    try:
        if ipython_hook is not None:
            ipython_hook.uninstall()
    finally:
        try:
            if manager is not None:
                manager.uninstall()
        finally:
            if reporter is not None:
                reporter.close()


__all__ = [
    "start",
    "stop",
    "install_asyncio",
    "__version__"
]