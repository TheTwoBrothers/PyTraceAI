import sys

original_hook = sys.excepthook


def pytraceai_exception_hook(exc_type, exc_value, exc_traceback):

    if issubclass(exc_type, KeyboardInterrupt):
        original_hook(exc_type, exc_value, exc_traceback)
        return

    original_hook(exc_type, exc_value, exc_traceback)

    print(
        "\n[PyTraceAI] Unhandled exception detected!",
        file=sys.stderr,
        flush=True
    )

    print("Exception Type:", exc_type.__name__)
    print("Exception Message:", str(exc_value))


sys.excepthook = pytraceai_exception_hook


def calculate(a, b):
    return a /b


calculate(10, 1)