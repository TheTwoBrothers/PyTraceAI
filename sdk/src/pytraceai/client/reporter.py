import queue
import threading

from .backend import BackendClient
from .config import BackendConfig


class BackendReporter:

    def __init__(self, config=None, client=None):
        self.config = config or BackendConfig()

        self._client = client or BackendClient(self.config)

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
                    self._client.send_report(payload)

                    with self._lock:
                        self._sent_reports += 1

                except Exception:
                    with self._lock:
                        self._failed_reports += 1

                finally:
                    self._queue.task_done()

        finally:
            try:
                self._client.close()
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

    def close(self, timeout=1.0):
        with self._lock:
            if self._closed:
                return

            self._closed = True
            self._stop_event.set()

        self._worker.join(timeout=timeout)