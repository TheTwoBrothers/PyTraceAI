import threading

from pytraceai.client import BackendConfig, BackendReporter


class FakeClient:

    def __init__(self, fail=False):
        self.reports = []
        self.fail = fail
        self.closed = False
        self.completed = threading.Event()

    def send_report(self, payload):
        if self.fail:
            self.completed.set()
            raise RuntimeError("Backend unavailable")

        self.reports.append(payload)
        self.completed.set()

    def close(self):
        self.closed = True


def test_reporter_sends_in_background():
    client = FakeClient()

    reporter = BackendReporter(
        config=BackendConfig(),
        client=client
    )

    payload = {"error": "test"}

    try:
        assert reporter.submit(payload)
        assert client.completed.wait(timeout=2)
    finally:
        reporter.close(timeout=2)

    assert client.reports == [payload]
    assert reporter.stats["sent"] == 1
    assert client.closed


def test_reporter_handles_backend_failure():
    client = FakeClient(fail=True)

    reporter = BackendReporter(
        config=BackendConfig(),
        client=client
    )

    try:
        assert reporter.submit({"error": "test"})
        assert client.completed.wait(timeout=2)
    finally:
        reporter.close(timeout=2)

    assert reporter.stats["failed"] == 1


def test_reporter_rejects_reports_after_close():
    client = FakeClient()

    reporter = BackendReporter(
        config=BackendConfig(),
        client=client
    )

    reporter.close(timeout=2)

    assert reporter.submit({"error": "test"}) is False