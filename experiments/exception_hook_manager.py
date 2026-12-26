import asyncio
import json
import sys
import threading
import weakref

from error_extractor import extract_error


class ExceptionHookManager:

    def __init__(self):
        self._active = False

        self._previous_sys_hook = None
        self._previous_thread_hook = None

        self._processing = threading.local()
        self._asyncio_handlers = weakref.WeakKeyDictionary()

        self._main_hook = self._handle_main_exception
        self._thread_hook = self._handle_thread_exception

    def install(self):

        if self._active:
            return

        self._previous_sys_hook = sys.excepthook
        self._previous_thread_hook = threading.excepthook

        sys.excepthook = self._main_hook
        threading.excepthook = self._thread_hook

        self._active = True

        print("[PyTraceAI] Main and threading hooks installed.")

    def install_asyncio(self, loop=None):

        if not self._active:
            raise RuntimeError("Install the manager first.")

        if loop is None:
            loop = asyncio.get_running_loop()

        if loop in self._asyncio_handlers:
            return

        previous = loop.get_exception_handler()
        state = {"active": True}

        def handler(current_loop, context):

            try:
                if previous is not None:
                    previous(current_loop, context)
                else:
                    current_loop.default_exception_handler(context)

            except Exception:
                current_loop.default_exception_handler(context)

            if not state["active"]:
                return

            exc_value = context.get("exception")

            if not isinstance(exc_value, BaseException):
                return

            if isinstance(exc_value, (KeyboardInterrupt, SystemExit)):
                return

            task = context.get("task") or context.get("future")

            extra = {
                "message": context.get("message"),
                "task_name": task.get_name() if task else None
            }

            self._process_exception(
                type(exc_value),
                exc_value,
                exc_value.__traceback__,
                "asyncio",
                extra
            )

        self._asyncio_handlers[loop] = (
            previous,
            handler,
            state
        )

        loop.set_exception_handler(handler)

        print("[PyTraceAI] Asyncio hook installed.")

    def _process_exception(
        self,
        exc_type,
        exc_value,
        exc_traceback,
        environment,
        extra=None
    ):

        if not self._active:
            return

        if isinstance(exc_value, (KeyboardInterrupt, SystemExit)):
            return

        if getattr(self._processing, "active", False):
            return

        self._processing.active = True

        try:
            error_data = extract_error(
                exc_type,
                exc_value,
                exc_traceback
            )

            payload = {
                "execution_environment": environment,
                "error": error_data
            }

            if extra:
                payload.update(extra)

            print(
                "\n[PyTraceAI] Exception detected:"
            )

            print(
                json.dumps(payload, indent=4),
                file=sys.stderr,
                flush=True
            )

        except Exception:
            pass

        finally:
            self._processing.active = False

    def _handle_main_exception(
        self,
        exc_type,
        exc_value,
        exc_traceback
    ):

        previous = (
            self._previous_sys_hook or sys.__excepthook__
        )

        self._call_original(
            previous,
            sys.__excepthook__,
            exc_type,
            exc_value,
            exc_traceback
        )

        self._process_exception(
            exc_type,
            exc_value,
            exc_traceback,
            "main_thread"
        )

    def _handle_thread_exception(self, args):

        previous = (
            self._previous_thread_hook
            or threading.__excepthook__
        )

        self._call_original(
            previous,
            threading.__excepthook__,
            args
        )

        if args.thread is not None:
            thread_name = args.thread.name
        else:
            thread_name = None

        self._process_exception(
            args.exc_type,
            args.exc_value,
            args.exc_traceback,
            "thread",
            {"thread_name": thread_name}
        )

    @staticmethod
    def _call_original(previous, fallback, *args):

        try:
            previous(*args)

        except Exception:
            try:
                fallback(*args)
            except Exception:
                pass

    def uninstall(self):

        if not self._active:
            return

        if sys.excepthook is self._main_hook:
            sys.excepthook = self._previous_sys_hook

        else:
            print(
                "[PyTraceAI] Main hook was replaced by another library."
            )

        if threading.excepthook is self._thread_hook:
            threading.excepthook = self._previous_thread_hook

        else:
            print(
                "[PyTraceAI] Thread hook was replaced by another library."
            )

        for loop, handlers in list(self._asyncio_handlers.items()):

            previous, handler, state = handlers

            state["active"] = False

            if not loop.is_closed():

                if loop.get_exception_handler() is handler:
                    loop.set_exception_handler(previous)

        self._asyncio_handlers.clear()

        self._active = False

        print("[PyTraceAI] Exception hooks removed.")