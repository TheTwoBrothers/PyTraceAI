
from collections import deque

from .error_extractor import extract_error


class IPythonIntegration:

    def __init__(self, shell):
        self.shell = shell
        self.installed = False

        self.current_cell = None
        self.current_cell_id = None
        self.recent_cells = deque(maxlen=5)

        self.latest_error = None

        self.previous_custom_exceptions = None
        self.previous_custom_tb = None
        self.installed_custom_tb = None

        self._handler = None

    def _capture_cell(self, info):

        if self.current_cell:
            self.recent_cells.append(self.current_cell)

        self.current_cell = info.raw_cell
        self.current_cell_id = getattr(info, "cell_id", None)

    def _handle_exception(
        self, shell, exc_type, exc_value, exc_traceback, tb_offset=None
    ):

        try:
            error_data = extract_error(
                exc_type,
                exc_value,
                exc_traceback
            )

            error_data["execution_environment"] = "jupyter"
            error_data["cell_source"] = self.current_cell
            error_data["cell_id"] = self.current_cell_id
            error_data["recent_cells"] = list(self.recent_cells)

            user_frames = [
                frame for frame in error_data["stack_frames"]
                if "/ipython/core/interactiveshell.py"
                not in frame["file_name"].replace("\\", "/").lower()
            ]

            error_data["user_stack_frames"] = user_frames

            if user_frames:
                error_data["failing_frame"] = user_frames[-1]

            self.latest_error = error_data

        except Exception:
            pass

        return shell.InteractiveTB.structured_traceback(
            exc_type,
            exc_value,
            exc_traceback,
            tb_offset=tb_offset
        )

    def install(self):

        if self.installed:
            return

        shell = self.shell

        self.previous_custom_exceptions = shell.custom_exceptions
        self.previous_custom_tb = shell.CustomTB

        def handler(
            ipython_shell, exc_type, exc_value, exc_traceback,
            tb_offset=None
        ):
            return self._handle_exception(
                ipython_shell,
                exc_type,
                exc_value,
                exc_traceback,
                tb_offset
            )

        self._handler = handler

        shell.events.register(
            "pre_run_cell",
            self._capture_cell
        )

        try:
            shell.set_custom_exc(
                (Exception,),
                handler
            )

            self.installed_custom_tb = shell.CustomTB
            self.installed = True

        except Exception:
            shell.events.unregister(
                "pre_run_cell",
                self._capture_cell
            )
            raise

    def uninstall(self):

        if not self.installed:
            return

        shell = self.shell

        shell.events.unregister(
            "pre_run_cell",
            self._capture_cell
        )

        if shell.CustomTB is self.installed_custom_tb:
            shell.custom_exceptions = self.previous_custom_exceptions
            shell.CustomTB = self.previous_custom_tb

        self.installed = False
        print("[PyTraceAI] Jupyter integration removed.")
