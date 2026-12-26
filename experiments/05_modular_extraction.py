import sys
import json

from error_extractor import extract_error


original_hook = sys.excepthook


def pytraceai_exception_hook(exc_type, exc_value, exc_traceback):

    original_hook(exc_type, exc_value, exc_traceback)

    if issubclass(exc_type, KeyboardInterrupt):
        return

    try:
        error_data = extract_error(
            exc_type,
            exc_value,
            exc_traceback
        )

        print("\n[PyTraceAI] Extracted Information:")

        print(
            json.dumps(error_data, indent=4),
            file=sys.stderr,
            flush=True
        )

    except Exception:
        pass


sys.excepthook = pytraceai_exception_hook


def calculate(a, b):
    result = a + "hello"
    return result


def process():
    return calculate(10, 0)


def main():
    process()


main()