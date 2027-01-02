import argparse
import os
import runpy
import sys
from pathlib import Path

import pytraceai


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pytraceai")
    subparsers = parser.add_subparsers(
        dest="command",
        required=True
    )

    run_parser = subparsers.add_parser(
        "run",
        help="Run a Python script with exception monitoring"
    )

    run_parser.add_argument(
        "--backend-url",
        default=os.getenv("PYTRACEAI_BACKEND_URL"),
        help="Send reports to this PyTraceAI backend"
    )
    run_parser.add_argument(
        "--privacy",
        choices=["redact", "ask", "local"],
        default="redact"
    )
    run_parser.add_argument("script")
    run_parser.add_argument(
        "script_args",
        nargs=argparse.REMAINDER
    )

    args = parser.parse_args(argv)

    script_path = Path(args.script).expanduser().resolve()

    if not script_path.is_file():
        parser.error(f"Script not found: {script_path}")

    pytraceai.start(
        capture_ipython=False,
        backend_url=args.backend_url,
        privacy_mode=args.privacy
    )

    sys.argv = [
        str(script_path),
        *args.script_args
    ]

    sys.path.insert(0, str(script_path.parent))

    # Hooks stay installed so an exception from the script is still reported.
    runpy.run_path(str(script_path), run_name="__main__")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
