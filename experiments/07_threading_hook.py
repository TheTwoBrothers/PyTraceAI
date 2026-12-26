import sys
import threading
import json

from error_extractor import extract_error


original_thread_hook = threading.excepthook


def pytraceai_thread_hook(args):

    original_thread_hook(args)

    if issubclass(args.exc_type, (KeyboardInterrupt, SystemExit)):
        return

    try:
        error_data = extract_error(
            args.exc_type,
            args.exc_value,
            args.exc_traceback
        )

        thread_data = {
            "execution_environment": "thread",
            "thread_name": args.thread.name if args.thread else None,
            "error": error_data
        }

        print("\n[PyTraceAI] Thread Exception Detected:")

        print(
            json.dumps(thread_data, indent=4),
            file=sys.stderr,
            flush=True
        )

    except Exception:
        pass


threading.excepthook = pytraceai_thread_hook


def background_task():
    result = 10 / 0


t = threading.Thread(
    target=background_task,
    name="PyTraceAI-Worker"
)

t.start()
t.join()

print("\nMain thread completed.")