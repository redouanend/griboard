"""M1: the visual bench (simulated models only, no call, no cost): the whole scenario written,
the visual measures, `--modele`, the hand-made examples, the API of /dev/banc."""

import asyncio
import json
from datetime import date
from pathlib import Path

from app.generation import banc_contenu as bc
from app.generation import visuel
from app.generation.journal import CallRecord
from app.providers.llm import get_llm
from app.scenario import cli
from app.scenario.check import validate_header
from app.scenario.drop import keep_without
from app.scenario.validate import validate_step
from tests.test_judge import client  # noqa: F401 - fixture

CONE = bc.EXAMPLES_DIR / "cone-cahier.json"
VISUEL = Path("docs/recette/contenu/ENONCES-VISUEL.md")


def simulated(spec):
    return get_llm(provider="simule")


def cone() -> dict:
    return json.loads(CONE.read_text(encoding="utf-8"))


def _figure(items: list[dict], acts: list[dict] | None = None, header: dict | None = None):
    return {
        "header": header or {},
        "steps": [
            {
                "id": "s1",
                "beats": [
                    {
                        "say": "x",
                        "do": [
                            {"do": "draw", "el": {"type": "figure", "id": "f", "items": items}},
                            *(acts or []),
                        ],
                    }
                ],
            }
        ],
    }


# --- the measures ------------------------------------------------------------------------


def test_the_hand_made_cone_is_visual():
    v = visuel.measure(cone())
    assert v.figures == 2
    assert v.animated_figures == ["cone", "graphe"]  # the water and the curve, one `t`
    assert v.linked_curves == ["h_curve"]
    assert v.animated_vars == ["t"]
    assert {"water", "surface", "h_curve", "h_dot"} <= set(v.animated_ids)
    assert v.gestures >= 3


def test_lines_at_fixed_levels_are_not_an_animation():
    """What Haiku drew: water lines at several levels, no variable."""
    items = [
        {"type": "line", "id": f"l{i}", "x1": 0, "y1": 100 - 20 * i, "x2": 50, "y2": 100 - 20 * i}
        for i in range(4)
    ]
    v = visuel.measure(_figure(items))
    assert v.figures == 1 and v.animated_figures == [] and v.linked_curves == []


def test_a_variable_set_only_or_moving_one_drawing_is_not_an_animated_figure():
    header = {"vars": [{"name": "t", "init": 0, "min": 0, "max": 9}]}
    items = [{"type": "circle", "id": "c", "cx": "10 * t", "cy": 5, "r": 3}]
    one = visuel.measure(_figure(items, [{"do": "animate", "var": "t", "to": 9, "dur": 3}], header))
    assert one.animated_figures == []  # one drawing only
    items.append({"type": "line", "id": "l", "x1": 0, "y1": 0, "x2": "10 * t", "y2": 0})
    jump = visuel.measure(_figure(items, [{"do": "set", "var": "t", "value": 9}], header))
    assert jump.animated_figures == []  # a jump, not a change over time
    run = visuel.measure(_figure(items, [{"do": "clock", "var": "t", "rate": 1}], header))
    assert run.animated_figures == ["f"]


def test_a_curve_through_defs_linked_to_the_scene():
    header = {
        "vars": [{"name": "t", "init": 0, "min": 0, "max": 8}],
        "defs": [{"name": "v", "expr": "3.5 * t"}, {"name": "x", "expr": "v * t / 2"}],
    }
    items = [
        {"type": "use", "id": "car", "symbol": "lib:voiture", "x": "20 + 2 * x", "y": 50},
        {
            "type": "axes",
            "id": "ax",
            "x": 0,
            "y": 100,
            "w": 200,
            "h": 100,
            "xr": [0, 8],
            "yr": [0, 30],
        },  # fmt: skip
        {"type": "curve", "id": "vt", "on": "ax", "fn": "3.5 * x", "domain": [0, "t"]},
        {"type": "point", "id": "dot", "on": "ax", "x": "t", "y": "v"},
    ]
    v = visuel.measure(_figure(items, [{"do": "animate", "var": "t", "to": 8, "dur": 6}], header))
    assert v.animated_figures == ["f"] and v.linked_curves == ["vt"]
    # a curve with only its own point: not linked to a scene
    alone = visuel.measure(
        _figure(items[1:], [{"do": "animate", "var": "t", "to": 8, "dur": 6}], header)
    )
    assert alone.animated_figures == ["f"] and alone.linked_curves == []


def test_refusals_about_an_animated_figure_by_kind():
    scenario = cone()
    v = visuel.measure(scenario)
    records = [
        CallRecord(
            "l",
            "scenario",
            "haiku",
            "h",
            "premier_jet",
            "s2",
            outcome="invalide",
            error_messages=[
                "overlap s2.beats[0] [water, lbl_h]: touches",
                "out_of_board s2 [graphe]: out_of_figure by 12 px",
                "expr s2 [surface]: domain of sqrt",
                "tex s5 [f_vol]: unknown command",
            ],
        ),  # fmt: skip
        CallRecord(
            "l",
            "scenario",
            "haiku",
            "h",
            "reprise_1",
            "s4",
            outcome="invalide",
            error_messages=["schema s4 [tab]: table rows"],
        ),  # fmt: skip
        CallRecord(
            "l",
            "scenario",
            "haiku",
            "h",
            "reprise_2",
            "s4",
            outcome="valide",
            dropped=["'stream' left out [animated]", "'lbl' left out"],
        ),  # fmt: skip
    ]
    out = visuel.with_records(v, scenario, records)
    assert out.refusals_about == 1
    assert out.refusal_kinds == {"géométrie": 1, "débordement": 1, "vars": 1}
    assert out.dropped_animated == ["s4 : 'stream' left out [animated]"]
    assert visuel.kind_of("schema s4 [tab]: table rows") == "moteurs"


def test_the_code_marks_an_animated_element_it_leaves_out():
    raw = cone()
    header = validate_header(raw["header"])
    steps = []
    for st in raw["steps"][:1]:
        steps.append(validate_step(st, header, steps).step)
    s2 = json.loads(json.dumps(raw["steps"][1]))
    for beat in s2["beats"]:  # the water drawn far out of its figure
        for act in beat["do"]:
            if act.get("el", {}).get("id") == "surface":
                act["el"]["cx"] = 5000
    report = validate_step(s2, header, steps)
    assert not report.ok
    kept = keep_without(s2, header, steps, report)
    assert kept is not None
    assert any("'surface'" in line and visuel.ANIMATED_MARK in line for line in kept.lines())


# --- the bench ---------------------------------------------------------------------------


def test_the_6_visual_statements_are_read():
    ids = [s.id for s in bc.read_statements(VISUEL)]
    assert ids == [
        "visuel-cone",
        "visuel-cuve",
        "visuel-voiture",
        "visuel-derivee",
        "visuel-ressort",
        "visuel-rag",
    ]


def test_the_whole_scenario_is_written_and_prepared(tmp_path):
    from app.routes.scenario import _prepare

    statements = bc.chosen(bc.read_statements(VISUEL), "visuel-cone")
    out = tmp_path / "v"
    assert asyncio.run(bc.run(statements, out, simulated, say=lambda _: None, model="haiku"))
    scenario = json.loads((out / "visuel-cone.scenario.json").read_text(encoding="utf-8"))
    assert scenario["header"]["layout"] == "cahier" and len(scenario["steps"]) > 3
    assert _prepare(scenario)["ok"]  # what the player asks before playing it
    state = json.loads((out / bc.STATE_FILE).read_text(encoding="utf-8"))
    assert state["visuel-cone"]["modele"] == "haiku"
    assert state["visuel-cone"]["visuel"]["figures"] >= 1
    lesson = (out / "visuel-cone.md").read_text(encoding="utf-8")
    assert "## Mesures visuelles (M1)" in lesson and "**animées**" in lesson
    summary = (out / bc.SUMMARY_FILE).read_text(encoding="utf-8")
    assert "## Mesures visuelles (M1)" in summary and "| [visuel-cone]" in summary
    # M1 (point 5): the hand-made examples, through the same checks, keep their animations
    assert "## Exemples faits main" in summary
    assert "**cone-cahier.json** : figures animées 2 → 2" in summary
    assert "dessins animés perdus : aucun" in summary


def test_the_model_is_chosen_for_this_bench_only():
    from app.config import get_settings

    statement = bc.read_statements(VISUEL)[0]
    for model in ("opus", "sonnet"):
        _, figures, records = asyncio.run(bc.write_lesson(statement, simulated, model=model))
        assert {r.model for r in records if r.role != "figure"} == {model}
        assert figures.modele == model
    assert get_settings().role_scenario == "haiku"  # the configuration is untouched


def test_cli_modele_folder_and_estimate(tmp_path, monkeypatch, capsys):
    asked: list[str] = []
    real = get_llm

    def spy(provider=None, **kw):
        asked.append(provider)
        return real(provider="simule")

    monkeypatch.setattr("app.providers.llm.get_llm", spy)
    monkeypatch.setattr(bc, "OUT_ROOT", tmp_path)
    code = cli.main(
        ["contenu", "--enonces", str(VISUEL), "--seulement", "visuel-rag", "--modele", "sonnet"]
    )
    assert code == 0 and set(asked) == {"simule"}
    said = capsys.readouterr().out
    assert "modèle du scénario et de l'escalade pour ce banc : sonnet" in said
    assert "≈ 0.270 $ par leçon" in said
    folder = tmp_path / f"visuel-sonnet-{date.today().isoformat()}"
    assert (folder / "visuel-rag.scenario.json").exists()
    assert bc.out_for_model("opus", date(2026, 12, 13)).name == "visuel-opus-2026-12-13"


def test_cli_refuses_another_model(capsys):
    try:
        cli.main(["contenu", "--modele", "gemini-flash"])
    except SystemExit as err:
        assert err.code == 2
    else:
        raise AssertionError("an unknown model was accepted")


# --- the API of /dev/banc ----------------------------------------------------------------


def test_bench_routes_list_and_serve_read_only(client, tmp_path, monkeypatch):  # noqa: F811
    from app.config import get_settings

    monkeypatch.setattr(bc, "OUT_ROOT", tmp_path)
    folder = tmp_path / "visuel-haiku-2026-12-13"
    folder.mkdir()
    (folder / "visuel-cone.scenario.json").write_text(CONE.read_text(encoding="utf-8"), "utf-8")
    entry = {"status": "valide", "modele": "haiku", "visuel": {"figures": 2}}
    (folder / bc.STATE_FILE).write_text(json.dumps({"visuel-cone": entry}), encoding="utf-8")
    (folder / "notes.json").write_text("{}", encoding="utf-8")  # not a lesson
    (tmp_path / "q2-sans-scenario").mkdir()  # an older run: nothing to replay
    got = client.get("/scenario/banc").json()["dossiers"]
    assert got == [
        {
            "nom": "visuel-haiku-2026-12-13",
            "lecons": [
                {
                    "id": "visuel-cone",
                    "statut": "valide",
                    "modele": "haiku",
                    **{"visuel": {"figures": 2}},
                }
            ],
        }
    ]
    lesson = client.get("/scenario/banc/visuel-haiku-2026-12-13/visuel-cone")
    assert lesson.status_code == 200 and lesson.json()["header"]["layout"] == "cahier"
    for bad in (
        "/scenario/banc/..%2F..%2Fapi/visuel-cone",
        "/scenario/banc/visuel-haiku-2026-12-13/..%2Fetat",
        "/scenario/banc/visuel-haiku-2026-12-13/visuel-rag",
        "/scenario/banc/autre/visuel-cone",
    ):
        assert client.get(bad).status_code == 404, bad
    monkeypatch.setenv("ENV", "production")
    get_settings.cache_clear()
    try:
        assert client.get("/scenario/banc").status_code == 404
        assert client.get("/scenario/banc/visuel-haiku-2026-12-13/visuel-cone").status_code == 404
    finally:
        monkeypatch.delenv("ENV")
        get_settings.cache_clear()
