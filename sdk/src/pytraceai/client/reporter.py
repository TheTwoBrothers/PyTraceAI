import queue
import threading

from .backend import BackendClient
from .config import BackendConfig


class BackendReporter:

    def __init__(
        self,
        config=None,
        client=None,
        on_diagnosis=None,
        on_error=None
    ):
        self.config = config or BackendConfig()

        self._client = client or BackendClient(self.config)

        self._on_diagnosis = on_diagnosis
        self._on_error = on_error

        self._queue = queue.Queue(
            maxsize=self.config.queue_size
        )

        self._stop_event = threading.Event()
        self._lock = threading.Lock()

        self._closed = False
        self._dropped_reports = 0
        self._failed_reports = 0
        self._sent_reports = 0

        self._worker = threading.Thread(
            target=self._run,
            name="PyTraceAI-BackendReporter",
            daemon=True
        )

        self._worker.start()

    def submit(self, payload):
        with self._lock:
            if self._closed:
                return False

            try:
                self._queue.put_nowait(payload)
                return True

            except queue.Full:
                self._dropped_reports += 1
                return False

    def __call__(self, payload):
        return self.submit(payload)

    def _run(self):
        try:
            while True:
                try:
                    payload = self._queue.get(timeout=0.1)

                except queue.Empty:
                    if self._stop_event.is_set():
                        break

                    continue

                try:
                    self._deliver(payload)

                finally:
                    self._queue.task_done()

        finally:
            try:
                self._client.close()
            except Exception:
                pass

    def _deliver(self, payload):
        try:
            response = self._client.send_report(payload)

        except Exception as exc:
            with self._lock:
                self._failed_reports += 1

            self._notify_error("Could not send the report", exc)
            return

        with self._lock:
            self._sent_reports += 1

        if self._on_diagnosis is None:
            return

        try:
            self._on_diagnosis(
                self._client.diagnose(response["request_id"])
            )

        except Exception as exc:
            self._notify_error("Report saved, but diagnosis failed", exc)

    def _notify_error(self, message, exc):
        if self._on_error is None:
            return

        response = getattr(exc, "response", None)
        reason = (
            f"HTTP {response.status_code}" if response is not None
            else type(exc).__name__
        )

        try:
            self._on_error(f"{message} ({reason}).")
        except Exception:
            pass

    @property
    def stats(self):
        with self._lock:
            return {
                "sent": self._sent_reports,
                "failed": self._failed_reports,
                "dropped": self._dropped_reports,
                "pending": self._queue.qsize()
            }

    def close(self, timeout=None):
        # By default, wait long enough to deliver what is already queued.
        if timeout is None:
            timeout = self.config.timeout_seconds

            if self._on_diagnosis is not None:
                timeout += self.config.diagnosis_timeout

        with self._lock:
            if self._closed:
                return

            self._closed = True
            self._stop_event.set()

        self._worker.join(timeout=timeout)
