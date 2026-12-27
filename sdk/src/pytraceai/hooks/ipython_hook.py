import json
import sys
from collections import deque

from ..extraction import extract_error
from ..privacy import sanitize_payload

class IPythonHook:

    def __init__(self, shell=None, on_exception=None, max_recent_cells=5):
        if max_recent_cells < 1:
            raise ValueError("max_recent_cells must be at least 1.")

        if shell is None:
            try:
                from IPython import get_ipython
            except ImportError as exc:
                raise RuntimeError(
                    "Install PyTraceAI with the jupyter extra."
                ) from exc

            shell = get_ipython()

        if shell is None:
            raise RuntimeError("No active IPython shell found.")

        self.shell = shell
        self.on_exception = on_exception
        self.recent_cells = deque(maxlen=max_recent_cells)
        self.current_cell = None
        self._installed = False
        self._previous_exceptions = None
        self._previous_handler = None

        self._cell_callback = self._record_cell
        self._handler = self._handle_exception

    def install(self):
        if self._installed:
            return

        self._previous_exceptions = getattr(
            self.shell, "custom_exceptions", ()
        )
        self._previous_handler = getattr(
            self.shell, "CustomTB", None
        )

        self.shell.events.register(
            "pre_run_cell", self._cell_callback
        )

        try:
            self.shell.set_custom_exc(
                (Exception,), self._handler
            )
        except Exception:
            self.shell.events.unregister(
                "pre_run_cell", self._cell_callback
            )
            raise

        self._installed = True

    def _record_cell(self, execution_info):
        source = getattr(execution_info, "raw_cell", "")

        self.current_cell = source
        if source:
            self.recent_cells.append(source)

    def _process_exception(self, exc_type, exc_value, tb):
        try:
            error_data = extract_error(
                exc_type, exc_value, tb
            )

            payload = {
                "execution_environment": "ipython",
                "error": error_data,
                "cell_source": self.current_cell,
                "recent_cells": list(self.recent_cells)
            }
            payload = sanitize_payload(payload)
            if self.on_exception is not None:
                self.on_exception(payload)
            else:
                print(
                    "\n[PyTraceAI] Exception detected:",
                    file=sys.stderr
                )
                print(
                    json.dumps(payload, indent=4),
                    file=sys.stderr,
                    flush=True
                )

        except Exception:
            pass

    def _handle_exception(
        self, shell, exc_type, exc_value, tb, tb_offset=None
    ):
        if isinstance(exc_value, (KeyboardInterrupt, SystemExit)):
            return shell.InteractiveTB.structured_traceback(
                exc_type, exc_value, tb, tb_offset=tb_offset
            )

        self._process_exception(exc_type, exc_value, tb)

        previous_handler = self._previous_handler
        previous_exceptions = self._previous_exceptions

        if (
            previous_handler is not None
            and previous_exceptions
            and isinstance(exc_value, previous_exceptions)
        ):
            try:
                return previous_handler(
                    shell, exc_type, exc_value, tb,
                    tb_offset=tb_offset
                )
            except Exception:
                pass

        return shell.InteractiveTB.structured_traceback(
            exc_type, exc_value, tb, tb_offset=tb_offset
        )

    def uninstall(self):
        if not self._installed:
            return

        try:
            self.shell.events.unregister(
                "pre_run_cell", self._cell_callback
            )
        except (ValueError, KeyError):
            pass

        if getattr(self.shell, "CustomTB", None) is self._handler:
            self.shell.set_custom_exc(
                self._previous_exceptions,
                self._previous_handler
            )

        self._installed = False