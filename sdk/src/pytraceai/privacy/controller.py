import json
import sys

from .sanitizer import sanitize_payload
from .terminal import RichTerminalConsent


class PrivacyController:

    MODES = {"redact", "ask", "local"}

    def __init__(self, mode="redact", consent_callback=None):
        if mode not in self.MODES:
            raise ValueError(
                f"Invalid privacy mode: {mode}. "
                f"Choose from {sorted(self.MODES)}."
            )

        if consent_callback is not None and not callable(consent_callback):
            raise ValueError("consent_callback must be callable.")

        if mode == "ask" and consent_callback is None:
            consent_callback = RichTerminalConsent()

        self.mode = mode
        self.consent_callback = consent_callback

    @staticmethod
    def _print_local(payload):
        print(
            "\n[PyTraceAI] Exception detected:",
            file=sys.stderr
        )
        print(
            json.dumps(payload, indent=4, default=str),
            file=sys.stderr,
            flush=True
        )

    def handle(self, payload, on_exception=None):
        safe_payload = sanitize_payload(payload)

        if self.mode == "local":
            self._print_local(safe_payload)
            return False

        if self.mode == "ask":
            try:
                approved = (
                    self.consent_callback(safe_payload) is True
                )
            except Exception:
                approved = False

            if not approved:
                return False

        if on_exception is not None:
            on_exception(safe_payload)
        else:
            self._print_local(safe_payload)

        return True