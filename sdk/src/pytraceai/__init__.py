import asyncio
from .extraction import CaptureConfig
from .hooks import ExceptionHookManager, IPythonHook
from .privacy import PrivacyController
__version__ = "0.1.0"

_manager = None
_ipython_hook = None


def start(
    on_exception=None,
    capture_ipython=True,
    privacy_mode="redact",
    consent_callback=None,
    capture_config=None
):
    global _manager, _ipython_hook
    capture_config = capture_config or CaptureConfig()

    if not isinstance(capture_config, CaptureConfig):
     raise TypeError("capture_config must be a CaptureConfig instance.")

    privacy_controller = PrivacyController(
    mode=privacy_mode,
    consent_callback=consent_callback,
    max_payload_bytes=capture_config.max_payload_bytes
)
    if _manager is not None:
        return

    manager = ExceptionHookManager(
    on_exception=on_exception,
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
    on_exception=on_exception,
    privacy_controller=privacy_controller,
    capture_config=capture_config
)
                ipython_hook.install()

    except Exception:
        if ipython_hook is not None:
            ipython_hook.uninstall()

        manager.uninstall()
        raise

    _manager = manager
    _ipython_hook = ipython_hook


def install_asyncio(loop=None):
    if _manager is None:
        raise RuntimeError("Call pytraceai.start() first.")

    _manager.install_asyncio(loop)


def stop():
    global _manager, _ipython_hook

    manager = _manager
    ipython_hook = _ipython_hook

    _manager = None
    _ipython_hook = None

    try:
        if ipython_hook is not None:
            ipython_hook.uninstall()
    finally:
        if manager is not None:
            manager.uninstall()


__all__ = [
    "start",
    "stop",
    "install_asyncio",
    "__version__"
]