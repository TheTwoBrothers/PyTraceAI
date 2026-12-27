import json

from rich.console import Console
from rich.panel import Panel
from rich.prompt import Confirm

from .sanitizer import sanitize_payload


class RichTerminalConsent:

    def __init__(self, console=None):
        self.console = console or Console(stderr=True)

    def __call__(self, payload):
        safe_payload = sanitize_payload(payload)

        content = json.dumps(
            safe_payload,
            indent=2,
            ensure_ascii=False,
            default=str
        )

        self.console.print(
            Panel(
                content,
                title="PyTraceAI - Privacy Preview",
                subtitle="Sensitive information has been redacted"
            )
        )

        return Confirm.ask(
            "Do you approve sending this report?",
            default=False,
            console=self.console
        )