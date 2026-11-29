"""Command line: `uv run python -m app.scenario.cli valider <file.json> [--no-fix] [--json]`.

Prints the report (fixes, then errors); exit code 0 when the scenario is valid, 1 otherwise.
"""

import argparse
import json
import sys
from pathlib import Path

from .validate import validate_scenario


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.scenario.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("valider", help="validate a scenario JSON file")
    check.add_argument("file", type=Path)
    check.add_argument("--no-fix", action="store_true", help="report without fixing")
    check.add_argument("--json", action="store_true", help="print the full JSON report")
    args = parser.parse_args(argv)
    try:
        raw = json.loads(args.file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        print(f"cannot read {args.file}: {err}", file=sys.stderr)
        return 1
    report = validate_scenario(raw, fix=not args.no_fix)
    if args.json:
        print(json.dumps(report.full(), ensure_ascii=False, indent=1))
    else:
        for f in report.fixes:
            print(f)
        for e in report.errors:
            print(e)
        dark = len(report.dark)
        print(
            f"{'ok' if report.ok else 'invalid'}: {len(report.fixes)} fix(es), "
            f"{len(report.errors)} error(s), {dark} dark color version(s)"
        )
    return 0 if report.ok else 1


if __name__ == "__main__":
    sys.exit(main())
