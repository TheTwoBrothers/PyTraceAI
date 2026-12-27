import subprocess
import sys


def run_cli(script):
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "pytraceai.cli",
            "run",
            str(script)
        ],
        capture_output=True,
        text=True,
        check=False
    )


def test_cli_runs_script_with_arguments(tmp_path):
    script = tmp_path / "hello.py"

    script.write_text(
        "import sys\n"
        "print('SCRIPT_ARGS:', sys.argv[1:])\n",
        encoding="utf-8"
    )

    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "pytraceai.cli",
            "run",
            str(script),
            "hello",
            "world"
        ],
        capture_output=True,
        text=True
    )

    assert result.returncode == 0
    assert "SCRIPT_ARGS: ['hello', 'world']" in result.stdout


def test_cli_captures_runtime_exception(tmp_path):
    script = tmp_path / "error.py"

    script.write_text(
        'raise ValueError("CLI runtime test")',
        encoding="utf-8"
    )

    result = run_cli(script)

    assert result.returncode != 0
    assert "ValueError: CLI runtime test" in result.stderr
    assert "[PyTraceAI] Exception detected:" in result.stderr
    assert '"error_type": "ValueError"' in result.stderr


def test_cli_captures_syntax_error(tmp_path):
    script = tmp_path / "syntax_error.py"

    script.write_text(
        'print("Missing closing bracket"\n',
        encoding="utf-8"
    )

    result = run_cli(script)

    assert result.returncode != 0
    assert "SyntaxError" in result.stderr
    assert "[PyTraceAI] Exception detected:" in result.stderr
    assert '"error_type": "SyntaxError"' in result.stderr