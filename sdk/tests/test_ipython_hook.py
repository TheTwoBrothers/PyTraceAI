from types import SimpleNamespace

from pytraceai.hooks import IPythonHook


class FakeEvents:

    def __init__(self):
        self.callbacks = {}

    def register(self, name, callback):
        self.callbacks[name] = callback

    def unregister(self, name, callback):
        if self.callbacks.get(name) is callback:
            del self.callbacks[name]


class FakeInteractiveTB:

    def structured_traceback(
        self, exc_type, exc_value, tb, tb_offset=None
    ):
        return ["Normal IPython traceback"]


class FakeShell:

    def __init__(self):
        self.events = FakeEvents()
        self.InteractiveTB = FakeInteractiveTB()
        self.custom_exceptions = ()
        self.CustomTB = None

    def set_custom_exc(self, exceptions, handler):
        self.custom_exceptions = exceptions
        self.CustomTB = handler


def test_ipython_exception_detection():
    events = []
    shell = FakeShell()

    hook = IPythonHook(
        shell=shell,
        on_exception=events.append
    )

    hook.install()

    shell.events.callbacks["pre_run_cell"](
        SimpleNamespace(raw_cell="x = 10\nprint(x)")
    )

    try:
        10 / 0
    except ZeroDivisionError as exc:
        result = shell.CustomTB(
            shell,
            type(exc),
            exc,
            exc.__traceback__
        )

    assert len(events) == 1
    assert events[0]["execution_environment"] == "ipython"
    assert events[0]["error"]["error_type"] == "ZeroDivisionError"
    assert events[0]["cell_source"] == "x = 10\nprint(x)"
    assert len(events[0]["recent_cells"]) == 1
    assert result == ["Normal IPython traceback"]

    hook.uninstall()


def test_ipython_hook_restoration():
    shell = FakeShell()

    original_handler = lambda *args, **kwargs: ["Previous handler"]
    original_exceptions = (ValueError,)

    shell.set_custom_exc(
        original_exceptions,
        original_handler
    )

    hook = IPythonHook(shell=shell)

    hook.install()

    assert shell.CustomTB is not original_handler

    hook.uninstall()

    assert shell.CustomTB is original_handler
    assert shell.custom_exceptions == original_exceptions
    assert "pre_run_cell" not in shell.events.callbacks


def test_ipython_install_is_idempotent():
    shell = FakeShell()
    hook = IPythonHook(shell=shell)

    hook.install()
    installed_handler = shell.CustomTB

    hook.install()

    assert shell.CustomTB is installed_handler

    hook.uninstall()
def test_ipython_callback_receives_sanitized_data():
    events = []
    shell = FakeShell()

    hook = IPythonHook(
        shell=shell,
        on_exception=events.append
    )

    hook.install()

    try:
        raise ValueError("password=fake-notebook-secret")
    except ValueError as exc:
        shell.CustomTB(
            shell,
            type(exc),
            exc,
            exc.__traceback__
        )

    hook.uninstall()

    error_message = events[0]["error"]["error_message"]

    assert "fake-notebook-secret" not in error_message
    assert "[REDACTED]" in error_message    