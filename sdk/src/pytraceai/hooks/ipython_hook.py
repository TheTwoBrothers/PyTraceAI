import inspect
from collections import deque

from ..extraction import extract_error, CaptureConfig
from ..privacy import PrivacyController


class IPythonHook:

    def __init__(
        self,
        shell=None,
        on_exception=None,
        max_recent_cells=None,
        privacy_controller=None,
        capture_config=None
    ):
        self.capture_config = capture_config or CaptureConfig()

        if not isinstance(self.capture_config, CaptureConfig):
            raise TypeError("capture_config must be a CaptureConfig instance.")

        if max_recent_cells is None:
            max_recent_cells = self.capture_config.max_recent_cells

        if type(max_recent_cells) is not int or max_recent_cells < 1:
            raise ValueError("max_recent_cells must be at least 1.")

        self.recent_cells = deque(maxlen=max_recent_cells)

        self.privacy_controller = (
            privacy_controller or PrivacyController(
                max_payload_bytes=self.capture_config.max_payload_bytes
            )
        )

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
            "pre_run_cell",
            self._cell_callback
        )

        try:
            self.shell.set_custom_exc(
                (Exception,),
                self._handler
            )
            self._installed_handler = self.shell.CustomTB
        except Exception:
            self.shell.events.unregister(
                "pre_run_cell",
                self._cell_callback
            )
            raise

        self._installed = True

    def _record_cell(self, execution_info):
        if not self.capture_config.include_notebook_cells:
            return

        source = getattr(execution_info, "raw_cell", "")

        self.current_cell = source

        if source:
            self.recent_cells.append(source)

    def _process_exception(self, exc_type, exc_value, tb):
        try:
            error_data = extract_error(
                exc_type,
                exc_value,
                tb,
                context_lines=self.capture_config.context_lines,
                include_locals=self.capture_config.include_locals,
                max_variables=self.capture_config.max_variables,
                max_value_chars=self.capture_config.max_value_chars
            )

            payload = {
                "execution_environment": "ipython",
                "error": error_data,
                "cell_source": self.current_cell,
                "recent_cells": list(self.recent_cells)
            }

            self.privacy_controller.handle(
                payload,
                self.on_exception
            )

        except Exception:
            pass

    def _handle_exception(
        self,
        shell,
        exc_type,
        exc_value,
        tb,
        tb_offset=None
    ):
        # IPython ignores the return value, so the traceback is shown here.
        self._show_traceback(shell, exc_type, exc_value, tb, tb_offset)

        if not isinstance(exc_value, (KeyboardInterrupt, SystemExit)):
            self._process_exception(exc_type, exc_value, tb)

    def _show_traceback(self, shell, exc_type, exc_value, tb, tb_offset):
        previous_handler = self._previous_handler
        previous_exceptions = self._previous_exceptions

        if (
            previous_handler is not None
            and previous_exceptions
            and isinstance(exc_value, previous_exceptions)
        ):
            # A handler registered through IPython is already bound.
            args = () if inspect.ismethod(previous_handler) else (shell,)

            try:
                previous_handler(
                    *args,
                    exc_type,
                    exc_value,
                    tb,
                    tb_offset=tb_offset
                )
                return
            except Exception:
                pass

        shell.showtraceback(
            (exc_type, exc_value, tb),
            tb_offset=tb_offset
        )

    def uninstall(self):
        if not self._installed:
            return

        try:
            self.shell.events.unregister(
                "pre_run_cell",
                self._cell_callback
            )
        except (ValueError, KeyError):
            pass

        if getattr(self.shell, "CustomTB", None) is self._installed_handler:
            # Assign directly: set_custom_exc would wrap the old handler again.
            self.shell.custom_exceptions = self._previous_exceptions
            self.shell.CustomTB = self._previous_handler

        self._installed = False
