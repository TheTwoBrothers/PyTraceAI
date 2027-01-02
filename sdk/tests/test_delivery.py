import http.server
import json
import subprocess
import sys
import threading

import pytest

from pytraceai.extraction import extract_error
from pytraceai.privacy import sanitize_text
from pytraceai.privacy.payload import limit_payload_size


class Handler(http.server.BaseHTTPRequestHandler):
    paths = []

    def do_POST(self):
        self.rfile.read(int(self.headers.get("content-length", 0)))
        self.paths.append(self.path)

        body = {"request_id": "abc"}

        if self.path.endswith("/abc/diagnose"):
            body = {
                "diagnosis": {"root_cause": "DIVIDED [BY] ZERO\x1b[2J"},
                "sources": [{"title": "Errors", "url": "https://docs"}]
            }

        data = json.dumps(body).encode()
        self.send_response(200)
        self.send_header("content-length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


@pytest.fixture
def backend():
    Handler.paths = []
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def run(code):
    return subprocess.run(
        [sys.executable, "-c", code],
        capture_output=True,
        text=True,
        timeout=60
    )


def test_crashing_script_delivers_report_and_prints_diagnosis(backend):
    result = run(
        "import pytraceai\n"
        f"pytraceai.start(backend_url={backend!r})\n"
        "1 / 0\n"
    )

    assert result.returncode == 1
    assert "ZeroDivisionError" in result.stderr
    assert "DIVIDED [BY] ZERO" in result.stderr
    assert "https://docs" not in result.stderr
    assert "\x1b[2J" not in result.stderr
    assert Handler.paths == [
        "/api/v1/diagnose",
        "/api/v1/reports/abc/diagnose"
    ]


def test_cli_sends_to_backend(backend, tmp_path):
    script = tmp_path / "crash.py"
    script.write_text("raise KeyError('x')\n", encoding="utf-8")

    result = subprocess.run(
        [sys.executable, "-m", "pytraceai.cli", "run",
         "--backend-url", backend, str(script)],
        capture_output=True,
        text=True,
        timeout=60
    )

    assert result.returncode == 1
    assert "DIVIDED [BY] ZERO" in result.stderr


def test_unreachable_backend_keeps_normal_traceback():
    result = run(
        "import pytraceai\n"
        "pytraceai.start(backend_url='http://127.0.0.1:1')\n"
        "1 / 0\n"
    )

    assert result.returncode == 1
    assert "Traceback (most recent call last)" in result.stderr
    assert "Could not send the report" in result.stderr


def test_deep_recursion_keeps_innermost_frames():
    def recurse(depth):
        if depth == 0:
            raise ValueError("bottom")
        recurse(depth - 1)

    try:
        recurse(200)
    except ValueError as exc:
        error = extract_error(type(exc), exc, exc.__traceback__)

    assert len(error["stack_frames"]) == 50
    assert "bottom" in error["failing_frame"]["code_line"]

    limited = limit_payload_size(
        {"execution_environment": "main_thread", "error": error}, 4096
    )

    assert all("file_name" in f for f in limited["error"]["stack_frames"])
    assert limited["error"]["full_traceback"].rstrip().endswith("bottom")


@pytest.mark.parametrize("url", [
    "postgresql://admin:hunter2@db/x",
    "redis://:hunter2@cache:6379/0",
    "mongodb+srv://admin:hunter2@cluster/x"
])
def test_database_url_passwords_are_redacted(url):
    assert "hunter2" not in sanitize_text(url)


def test_real_ipython_hook_is_removed():
    shell_module = pytest.importorskip("IPython.core.interactiveshell")

    from pytraceai.hooks import IPythonHook

    shell = shell_module.InteractiveShell.instance()
    before = shell.CustomTB, shell.custom_exceptions

    hook = IPythonHook(shell=shell)
    hook.install()
    hook.uninstall()

    assert (shell.CustomTB, shell.custom_exceptions) == before


def test_real_ipython_still_shows_the_traceback(capsys):
    shell_module = pytest.importorskip("IPython.core.interactiveshell")

    from pytraceai.hooks import IPythonHook

    shell = shell_module.InteractiveShell.instance()
    events = []
    hook = IPythonHook(shell=shell, on_exception=events.append)
    hook.install()

    try:
        shell.run_cell("1 / 0")
    finally:
        hook.uninstall()

    assert "ZeroDivisionError" in capsys.readouterr().out
    assert len(events) == 1
