import sys

_original_hook = None


def pytraceai_exception_hook(exc_type, exc_value, exc_traceback):

    hook = _original_hook or sys.__excepthook__

    hook(exc_type, exc_value, exc_traceback)

    if issubclass(exc_type, KeyboardInterrupt):
        return

    print("\n[PyTraceAI] Exception detected!")


def install_exception_hook():

    global _original_hook

    if _original_hook is not None:
        print("PyTraceAI hook is already installed.")
        return

    _original_hook = sys.excepthook
    sys.excepthook = pytraceai_exception_hook

    print("PyTraceAI hook installed.")


def uninstall_exception_hook():

    global _original_hook

    if _original_hook is None:
        print("PyTraceAI hook is not installed.")
        return

    if sys.excepthook is not pytraceai_exception_hook:
        print("Another library replaced the current hook.")
        return

    sys.excepthook = _original_hook
    _original_hook = None

    print("PyTraceAI hook removed.")


previous_hook = sys.excepthook

install_exception_hook()

install_exception_hook()

print(
    "Hook active:",
    sys.excepthook is pytraceai_exception_hook
)

uninstall_exception_hook()

print(
    "Original hook restored:",
    sys.excepthook is previous_hook
)