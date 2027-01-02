import re
from collections.abc import Mapping


REDACTED = "[REDACTED]"

SECRET_WORDS = {
    "password",
    "passwd",
    "secret",
    "apikey",
    "token",
    "credential",
    "credentials",
    "authorization",
    "cookie",
}

COMPOUND_SECRET_KEYS = {
    ("api", "key"),
    ("access", "key"),
    ("private", "key"),
    ("client", "secret"),
    ("access", "token"),
    ("refresh", "token"),
    ("session", "id"),
}


def _is_sensitive_key(key):
    key = str(key)

    key = re.sub(
        r"([A-Z]+)([A-Z][a-z])",
        r"\1_\2",
        key
    )

    key = re.sub(
        r"([a-z0-9])([A-Z])",
        r"\1_\2",
        key
    ).lower()

    tokens = re.findall(r"[a-z0-9]+", key)

    if any(token in SECRET_WORDS for token in tokens):
        return True

    for first, second in COMPOUND_SECRET_KEYS:
        for i in range(len(tokens) - 1):
            if tokens[i] == first and tokens[i + 1] == second:
                return True

    return False


_SECRET_ASSIGNMENT = re.compile(
    r"""(?P<key>"[A-Za-z_][A-Za-z0-9_.-]*"|'[A-Za-z_][A-Za-z0-9_.-]*'|[A-Za-z_][A-Za-z0-9_.-]*)(?P<separator>\s*[:=]\s*)(?P<value>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|[^\s,;}\]]+)"""
)

_PATTERNS = [
    (
        re.compile(
            r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----.*?-----END [A-Z0-9 ]*PRIVATE KEY-----",
            re.DOTALL
        ),
        REDACTED
    ),
    (
        re.compile(
            r"\b([a-z][a-z0-9+.-]*://)[^\s/:@]*:[^\s/]+@",
            re.IGNORECASE
        ),
        r"\1[REDACTED]@"
    ),
    (
        re.compile(
            r"\bAuthorization\s*:\s*(?:Bearer|Basic)\s+[^\s,;]+",
            re.IGNORECASE
        ),
        "Authorization: [REDACTED]"
    ),
    (
        re.compile(
            r"\bBearer\s+[A-Za-z0-9._~+/=-]{8,}",
            re.IGNORECASE
        ),
        "Bearer [REDACTED]"
    ),
    (
        re.compile(r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b"),
        REDACTED
    ),
    (
        re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b"),
        REDACTED
    ),
    (
        re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{16,}\b"),
        REDACTED
    ),
    (
        re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b"),
        REDACTED
    ),
    (
        re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}\b"),
        REDACTED
    ),
    (
        re.compile(
            r"\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\b"
        ),
        REDACTED
    )
]


def sanitize_text(text):
    if not isinstance(text, str):
        return text

    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)

    def replace_assignment(match):
        key = match.group("key").strip("\"'")

        if not _is_sensitive_key(key):
            return match.group(0)

        value = match.group("value")

        if value.startswith(("'", '"')):
            value = value[0] + REDACTED + value[-1]
        else:
            value = REDACTED

        return (
            match.group("key")
            + match.group("separator")
            + value
        )

    return _SECRET_ASSIGNMENT.sub(replace_assignment, text)


def sanitize_payload(payload):
    if isinstance(payload, Mapping):
        sanitized = {}

        for key, value in payload.items():
            if _is_sensitive_key(key):
                sanitized[key] = REDACTED
            else:
                sanitized[key] = sanitize_payload(value)

        return sanitized

    if isinstance(payload, list):
        return [sanitize_payload(item) for item in payload]

    if isinstance(payload, tuple):
        return tuple(sanitize_payload(item) for item in payload)

    if isinstance(payload, str):
        return sanitize_text(payload)

    return payload
