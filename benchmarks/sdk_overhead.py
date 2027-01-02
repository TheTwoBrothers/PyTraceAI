"""Time what the SDK adds when an exception is handled. No network involved."""
import statistics
import sys
import time

from pytraceai.extraction import extract_error
from pytraceai.privacy import PrivacyController


def fail(depth):
    if depth == 0:
        raise ValueError("password=example")
    fail(depth - 1)


def main(runs=500, depth=10):
    try:
        fail(depth)
    except ValueError:
        exc_info = sys.exc_info()

    controller = PrivacyController()
    times = []

    for _ in range(runs):
        start = time.perf_counter()
        payload = {
            "execution_environment": "main_thread",
            "error": extract_error(*exc_info)
        }
        controller.handle(payload, lambda report: None)
        times.append((time.perf_counter() - start) * 1000)

    times.sort()
    print(f"capture + redact, {runs} runs, {depth + 2} frames")
    print(f"median {statistics.median(times):.2f} ms")
    print(f"p95    {times[int(runs * 0.95)]:.2f} ms")


if __name__ == "__main__":
    main()
