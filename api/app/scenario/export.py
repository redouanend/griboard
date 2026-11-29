"""Write the JSON Schema of the scenario: `uv run python -m app.scenario.export`.

The schema is committed; web/ generates its TypeScript types from it (npm run gen:types).
"""

import json
from pathlib import Path
from typing import Any

from .models import Scenario

SCHEMA_PATH = Path(__file__).with_name("scenario.schema.json")


def _strip_titles(node: Any, keep: bool = False) -> Any:
    """Drop field titles (they would become noise type aliases in TS); keep model titles."""
    if isinstance(node, dict):
        out = {}
        for key, value in node.items():
            if key == "title" and not keep and isinstance(value, str):
                continue
            if key == "$defs":
                out[key] = {name: _strip_titles(d, keep=True) for name, d in value.items()}
            elif key == "properties":
                out[key] = {name: _strip_titles(p) for name, p in value.items()}
            else:
                out[key] = _strip_titles(value)
        return out
    if isinstance(node, list):
        return [_strip_titles(item) for item in node]
    return node


def build_schema() -> dict:
    schema = _strip_titles(Scenario.model_json_schema(), keep=True)
    return {"$schema": "https://json-schema.org/draft/2020-12/schema", **schema}


def render_schema() -> str:
    return json.dumps(build_schema(), indent=2, ensure_ascii=False) + "\n"


def main() -> None:
    SCHEMA_PATH.write_text(render_schema(), encoding="utf-8", newline="\n")
    print(f"wrote {SCHEMA_PATH}")


if __name__ == "__main__":
    main()
