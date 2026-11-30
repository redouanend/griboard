"""Command line (run from api/):

- `uv run python -m app.scenario.cli valider <file.json> [--no-fix] [--json]`: prints the
  report (fixes, then errors); exit code 0 when the scenario is valid, 1 otherwise.
- `uv run python -m app.scenario.cli index [--write | --check | --taille]`: the generated
  blocks of docs/PROMPT_SCENARIO.md (element signatures, `lib:` symbols, annexed examples);
  `--write` rewrites them in the prompt, `--check` exits 1 if the prompt is out of date,
  `--taille` prints its estimated size in tokens.
- `uv run python -m app.scenario.cli recette [--dir D] [--captures C] [--out RAPPORT.md]`:
  validates docs/recette/scenarios/NN-*.json and writes docs/recette/RAPPORT.md (exit 0 even
  when scenarios are invalid: the report says so; 1 only if the report cannot be written).
"""

import argparse
import json
import sys
from pathlib import Path

from . import prompt, recette
from .validate import validate_scenario


def _valider(args: argparse.Namespace) -> int:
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


def _index(args: argparse.Namespace) -> int:
    path: Path = args.prompt
    current = path.read_text(encoding="utf-8")
    fresh = prompt.render(current)
    if args.write:
        if fresh != current:
            path.write_text(fresh, encoding="utf-8", newline="\n")
        print(f"{path.name} written")
    elif args.check:
        if fresh != current:
            print(f"{path.name} is out of date: run `python -m app.scenario.cli index --write`")
            return 1
        print(f"{path.name} is up to date")
    if args.taille or args.write:
        s = prompt.prompt_sizes(fresh)
        print(
            f"prompt: {s['chars']} chars, ~{s['tokens']} tokens "
            f"(~{s['tokens_without_examples']} without the examples)"
        )
    if not (args.write or args.check or args.taille):
        print(prompt.index_block())
    return 0


def _recette(args: argparse.Namespace) -> int:
    rows = recette.run(args.dir, args.captures)
    text = recette.render_report(rows, args.dir, args.captures, args.out)
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8", newline="\n")
    except OSError as err:
        print(f"cannot write {args.out}: {err}", file=sys.stderr)
        return 1
    print(recette.summary(rows))
    print(f"report: {args.out}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="python -m app.scenario.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("valider", help="validate a scenario JSON file")
    check.add_argument("file", type=Path)
    check.add_argument("--no-fix", action="store_true", help="report without fixing")
    check.add_argument("--json", action="store_true", help="print the full JSON report")
    index = sub.add_parser("index", help="generated blocks of the scenario prompt")
    index.add_argument("--prompt", type=Path, default=prompt.PROMPT_FILE)
    mode = index.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="rewrite the blocks in the prompt")
    mode.add_argument("--check", action="store_true", help="exit 1 if the prompt is stale")
    index.add_argument("--taille", action="store_true", help="estimated size in tokens")
    run = sub.add_parser("recette", help="validate the acceptance scenarios, write the report")
    run.add_argument("--dir", type=Path, default=recette.SCENARIOS_DIR)
    run.add_argument("--captures", type=Path, default=recette.CAPTURES_DIR)
    run.add_argument("--out", type=Path, default=recette.REPORT_FILE)
    args = parser.parse_args(argv)
    return {"valider": _valider, "index": _index, "recette": _recette}[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
