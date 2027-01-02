# PyTraceAI

Catches unhandled Python exceptions, redacts secrets, and prints an AI diagnosis
from your own PyTraceAI backend.

```python
import pytraceai

pytraceai.start(backend_url="http://127.0.0.1:8000")
```

Or without changing your code:

```
pytraceai run --backend-url http://127.0.0.1:8000 script.py
```

Your normal traceback is printed as usual. If the backend is down you get one
warning line. When a script crashes, Python waits at exit for the diagnosis.

## Options for `pytraceai.start()`

| Option | Default | Meaning |
|---|---|---|
| `backend_url` | `None` | Without it, reports are only printed locally |
| `diagnose` | `True` | `False` only stores the report on the backend |
| `privacy_mode` | `"redact"` | `redact`, `ask` (confirm each report) or `local` (never send) |
| `diagnosis_timeout` | `90.0` | Seconds to wait for a diagnosis |
| `backend_timeout` | `5.0` | Seconds to wait when sending a report |
| `api_key` | `PYTRACEAI_API_KEY` | Needed if the backend sets one |
| `capture_config` | `CaptureConfig()` | Context lines, local variables, size limits |
| `on_exception` | `None` | Called with each redacted report |

For asyncio, call `pytraceai.install_asyncio()` inside the running loop to capture
errors from tasks. Jupyter: `pip install "pytraceai[jupyter]"`.

## Privacy

A report holds the exception, traceback, file paths and nearby source lines, and in
notebooks the recent cells. Local variables are off by default. Redaction is
pattern-based and **can miss secrets**; use `ask` or `local` for sensitive code.
The backend stores reports and sends them to Google Gemini.

## Troubleshooting

- `Could not send the report (ConnectError)`: the backend is not running.
- `diagnosis failed (HTTP 503)`: the backend has no `GEMINI_API_KEY`.
- `diagnosis failed (HTTP 401)`: the API keys do not match.
