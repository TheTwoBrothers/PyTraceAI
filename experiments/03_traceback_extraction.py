import sys
import traceback
import json

original_hook = sys.excepthook


def pytraceai_exception_hook(exc_type, exc_value, exc_traceback):

    original_hook(exc_type, exc_value, exc_traceback)

    if issubclass(exc_type, KeyboardInterrupt):
        return

    frames = traceback.extract_tb(exc_traceback)

    stack_frames = []

    for frame in frames:
        stack_frames.append({
            "file_name": frame.filename,
            "line_number": frame.lineno,
            "function_name": frame.name,
            "code_line": frame.line
        })

    full_traceback = "".join(
        traceback.format_exception(
            exc_type,
            exc_value,
            exc_traceback
        )
    )

    error_data = {
        "error_type": exc_type.__name__,
        "error_message": str(exc_value),
        "stack_frames": stack_frames,
        "full_traceback": full_traceback
    }

    print("\n[PyTraceAI] Extracted Error Information:")

    print(json.dumps(error_data, indent=4))


sys.excepthook = pytraceai_exception_hook


def calculate(a, b):
   return a + "hello"


def process():
    return calculate(10, 0)


def main():
    process()


main()