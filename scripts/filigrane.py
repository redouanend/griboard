"""B0d: the watermark of the home page as static files.

Each visit of `/` used to call `GET /scenario/exemples/<name>` then `POST /scenario/preparer`
four times (free, but heavy for the server). The four scenes of `web/src/lib/home/scenes.ts`
are prepared here once, with the same function as the route (`prepare_scenario`, default board
font), and written to `web/public/filigrane/<name>.json`: the home page reads them as plain files
(served by Next, cached by the browser).

    cd api; uv run python ../scripts/filigrane.py           # write the files
    cd api; uv run python ../scripts/filigrane.py --check   # CI: fail if they are out of date
"""

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "api"))

from app.scenario.metrics import DEFAULT_FONT  # noqa: E402
from app.scenario.prepare import prepare_scenario  # noqa: E402

EXAMPLES = ROOT / "api" / "app" / "scenario" / "exemples"
SCENES_TS = ROOT / "web" / "src" / "lib" / "home" / "scenes.ts"
OUT = ROOT / "web" / "public" / "filigrane"


def scenes() -> list[tuple[str, bool]]:
    """(example, metric) of each scene, read from scenes.ts (one source of truth)."""
    text = SCENES_TS.read_text(encoding="utf-8")
    block = text.split("export const SCENES", 1)[1].split("];", 1)[0]
    found = re.findall(r"\{\s*example:\s*\"([\w-]+)\"([^}]*)\}", block)
    if not found:
        raise SystemExit(f"no scene found in {SCENES_TS}")
    return [(name, bool(re.search(r"metric:\s*true", rest))) for name, rest in found]


def metric(text: str) -> str:
    """Same as `metric()` of scenes.ts: the cone example is shown in metres."""
    # re.ASCII: `\b` as in JavaScript (« ft³ » becomes « m³ »)
    text = re.sub(r"\bft\b", "m", text, flags=re.ASCII)
    text = re.sub(r"\bpieds cubes\b", "mètres cubes", text, flags=re.ASCII)
    return re.sub(r"\bpied(s?)\b", r"mètre\1", text, flags=re.ASCII)


def build(name: str, in_metres: bool) -> str:
    raw = json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))
    if in_metres:
        raw = json.loads(metric(json.dumps(raw, ensure_ascii=False)))
    prepared = prepare_scenario(raw, False, DEFAULT_FONT)
    if not prepared.get("scenario") or not prepared.get("layout"):
        raise SystemExit(f"{name}: the example does not prepare ({prepared.get('errors')})")
    return json.dumps(prepared, ensure_ascii=False, separators=(",", ":")) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="fail if a file is out of date")
    args = parser.parse_args()
    wanted = {f"{name}.json": build(name, m) for name, m in scenes()}
    stale = []
    for file, text in wanted.items():
        path = OUT / file
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current != text:
            stale.append(file)
            if not args.check:
                OUT.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")
    extra = sorted(p.name for p in OUT.glob("*.json") if p.name not in wanted)
    if args.check:
        if stale or extra:
            print(f"out of date: {stale + extra}; run `uv run python ../scripts/filigrane.py`")
            return 1
        print(f"{len(wanted)} watermark files up to date")
        return 0
    for name in extra:
        (OUT / name).unlink()
    print(f"written: {stale or 'nothing (up to date)'}; removed: {extra or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
