import re

from rich.console import Console
from rich.panel import Panel
from rich.text import Text


def _clean(value):
    # Model output is untrusted: strip terminal control characters.
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]", "", str(value))


def print_notice(message):
    Console(stderr=True).print(Text(f"[PyTraceAI] {_clean(message)}"))


def print_diagnosis(response):
    diagnosis = response["diagnosis"]
    parts = []

    for title, key in (
        ("Root cause", "root_cause"),
        ("Explanation", "explanation"),
        ("Suggested fix", "suggested_fix"),
        ("Example", "code_example")
    ):
        if diagnosis.get(key):
            parts.append(f"{title}:\n{diagnosis[key]}")

    if diagnosis.get("limitations"):
        parts.append(
            "Limitations:\n- " + "\n- ".join(diagnosis["limitations"])
        )

    Console(stderr=True).print(Panel(
        Text(_clean("\n\n".join(parts))),
        title="PyTraceAI diagnosis",
        subtitle=_clean(f"confidence: {diagnosis.get('confidence', 'unknown')}")
    ))
