"""Content validation (S03b): contrast, LaTeX, computed numbers, answers, endpoint, CLI."""

import copy
import json
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.scenario import colors as co
from app.scenario.answers import check_answer, read_number, unit_known
from app.scenario.checks import Env, symbolic
from app.scenario.cli import main as cli
from app.scenario.models import ChoiceAnswer, ExprAnswer, Header, NumberAnswer, TextAnswer
from app.scenario.tex import tex_errors, tex_extent
from app.scenario.validate import validate_scenario

EXAMPLES = Path(__file__).parents[1] / "app" / "scenario" / "exemples"
FIXTURE = Path(__file__).parent / "fixtures" / "math_boxes.json"
_CONE = json.loads((EXAMPLES / "cone.json").read_text("utf-8"))


def cone() -> dict:
    return copy.deepcopy(_CONE)


def find(node, el_id: str) -> dict:
    """The element with this id anywhere in a raw scenario."""
    if isinstance(node, dict):
        if node.get("id") == el_id and "type" in node:
            return node
        values = node.values()
    elif isinstance(node, list):
        values = node
    else:
        return None
    for v in values:
        hit = find(v, el_id)
        if hit is not None:
            return hit
    return None


def of(report, kind: str) -> list:
    return [e for e in report.errors if e.type == kind]


# --- Contrast -----------------------------------------------------------------------------------


def test_contrast_ratio_and_boards():
    assert co.contrast((0, 0, 0), (1, 1, 1)) == pytest.approx(21)
    assert co.ratio("#000000", co.LIGHT_BOARD) > 18
    assert co.ratio("#FFFFFF", co.DARK_BOARD) > 14
    # a fill is mixed with the board according to its opacity
    assert co.ratio("#000000", co.LIGHT_BOARD, 0.2) < co.ratio("#000000", co.LIGHT_BOARD)


def test_too_light_text_is_darkened_with_the_same_hue():
    raw = cone()
    find(raw, "h_val")["color"] = "#5DADE2"  # light blue: 2.4:1
    report = validate_scenario(raw)
    assert report.ok, [str(e) for e in report.errors]
    fix = next(f for f in report.fixes if f.id == "h_val")
    new = re.search(r"-> (#[0-9A-F]{6})", fix.msg).group(1)
    assert co.ratio(new, co.LIGHT_BOARD) >= co.TEXT_MIN
    hue_old = co.to_oklch(co.parse_hex("#5DADE2"))[2]
    hue_new = co.to_oklch(co.parse_hex(new))[2]
    assert abs(hue_old - hue_new) < 0.05
    fixed = report.scenario.steps[1].beats
    assert any(a.el.color == new for b in fixed for a in b.do if getattr(a, "el", None)
               and a.el.id == "h_val")  # fmt: skip


def test_impossible_color_is_returned_with_a_suggestion():
    raw = cone()
    find(raw, "h_val")["color"] = "#FFF59D"  # pale yellow text: unrecognisable once dark
    report = validate_scenario(raw)
    (err,) = of(report, "contrast")
    assert err.ids == ("h_val",) and "4.5:1" in err.msg
    assert err.suggest.startswith("darken `h_val` to #")


def test_dark_version_is_computed_for_a_dark_color():
    raw = cone()
    find(raw, "h_val")["color"] = "#1A3A5C"  # navy: fine on white, too dark on anthracite
    report = validate_scenario(raw)
    assert report.ok
    dark = report.dark["h_val"]["color"]
    assert co.ratio(dark, co.DARK_BOARD) >= co.TEXT_MIN
    assert abs(co.to_oklch(co.parse_hex(dark))[2] - co.to_oklch(co.parse_hex("#1A3A5C"))[2]) < 0.1
    assert report.full()["dark"]["h_val"]["color"] == dark


def test_decorative_fill_has_no_minimum_but_a_solid_fill_has():
    raw = cone()
    water = find(raw, "water")
    water["fill"] = "#FADBD8"  # pastel, decorative (its stroke draws the shape)
    assert not of(validate_scenario(raw), "contrast")
    water["fill"] = water["color"] = "#F9E79F"  # solid shape in pale yellow
    report = validate_scenario(raw)
    assert any(e.ids == ("water",) and e.msg.startswith("fill") for e in of(report, "contrast"))


# --- LaTeX --------------------------------------------------------------------------------------


def test_calibrated_formulas_are_all_accepted():
    for box in json.loads(FIXTURE.read_text("utf-8")):
        assert tex_errors(box["tex"]) == (), box["tex"]


def test_estimate_is_never_smaller_than_mathjax_fira():
    """The upper bound (at most 40 % larger) is checked against the widest of MathJax-Fira and
    the handwriting fonts since S08i (tests/test_handmath.py)."""
    boxes = json.loads(FIXTURE.read_text("utf-8"))
    assert len(boxes) >= 40
    for box in boxes:
        tex = re.sub(r"\{\{[^{}]+?\}\}", "88.8", box["tex"])
        w, h = tex_extent(tex, box["display"], ink=False)
        assert box["w"] <= w, (box["tex"], w, box["w"])
        assert box["h"] <= h, (box["tex"], h, box["h"])
        assert tex_extent(tex, box["display"]) >= (w, h)  # the ink is never less


# Enlarged bars (S05, then MathJax-Fira in S07c): with the TeX font MathJax drew them 1.5 times
# as tall as their box; with MathJax-Fira their ink is their box (SVG paths read in Node).
# (formula, ink height in em, box height in em)
BAR_INK = [
    (r"\big|", 1.319, 1.319),
    (r"\Big|", 1.647, 1.647),
    (r"\bigg|", 2.303, 2.303),
    (r"\Bigg|", 2.631, 2.631),
    (r"\Big\|", 1.647, 1.647),
    (r"x\Big|_{h=5}", 1.691, 1.691),
    (r"\left|\frac{1}{2}\right|", 2.303, 2.303),
    (r"\frac{dh}{dt}\Big|_{h=5} = \frac{1}{2\pi} \approx 0{,}16 \text{ ft/min}", 2.197, 2.197),
]


@pytest.mark.parametrize(("tex", "ink", "box"), BAR_INK)
def test_estimate_covers_the_ink_of_enlarged_bars(tex, ink, box):
    _, h = tex_extent(tex, True)
    assert ink <= h <= 1.4 * ink, (tex, h, ink)
    assert tex_extent(tex, True, ink=False)[1] >= box


@pytest.mark.parametrize(
    ("tex", "error"),
    [
        (r"\href{http://x}{a}", r"forbidden command \href"),
        (r"\def\x{1} \x", r"forbidden command \def"),
        (r"\frobnicate{x}", r"unknown command \frobnicate"),
        (r"\frac{1}{2", "missing '}'"),
        (r"x}", "'}' without '{'"),
        (r"\left( x", r"\left without \right"),
        (r"\begin{tabular}{c} x \end{tabular}", "unknown environment 'tabular'"),
        (r"\begin{cases} x \end{aligned}", "without"),
        (r"a & b", "only allowed inside an environment"),
        (r"\frac{1}", r"missing argument for \frac"),
        (r"x^", "missing argument after '^'"),
        (r"x^2^3", "double superscript"),
    ],
)
def test_tex_errors(tex, error):
    assert any(error in e for e in tex_errors(tex)), tex_errors(tex)


def test_forbidden_command_and_missing_brace_in_a_scenario():
    raw = cone()
    find(raw, "f_vol")["tex"] = r"V = \frac{1}{3}\pi r^2 h \href{x}{y}"
    find(raw, "h_val")["text"] = "hauteur $\\sqrt{h$ ft"
    report = validate_scenario(raw)
    msgs = [e.msg for e in of(report, "tex")]
    assert any(r"forbidden command \href" in m and "'f_vol'.tex" in m for m in msgs)
    assert any("missing '}'" in m and "'h_val'.text" in m for m in msgs)


def test_unbalanced_dollar_in_a_text():
    raw = cone()
    find(raw, "h_val")["text"] = "coûte 5 $"
    assert any("unbalanced '$'" in e.msg for e in of(validate_scenario(raw), "tex"))


# --- Computed numbers ---------------------------------------------------------------------------


def _with_consts(raw: dict) -> dict:
    raw["header"]["consts"] = [
        {"name": "a", "value": 1},
        {"name": "b", "value": -3},
        {"name": "c", "value": -4},
    ]
    return raw


def test_right_check_passes_and_wrong_check_is_a_calc_error():
    raw = _with_consts(cone())
    title = find(raw, "title")
    title["checks"] = [{"expr": "b^2 - 4*a*c", "value": 25}]
    assert validate_scenario(raw).ok
    title["checks"] = [{"expr": "b^2 - 4*a*c", "value": 26}]
    (err,) = of(validate_scenario(raw), "calc")
    assert err.ids == ("title",) and "says 26, computed 25" in err.msg
    assert "{{b^2 - 4*a*c}}" in err.suggest


def test_check_tolerance_defaults_to_half_a_unit_of_the_last_decimal():
    raw = cone()
    find(raw, "title")["checks"] = [{"expr": "1 / (2 * pi)", "value": 0.159}]
    assert validate_scenario(raw).ok  # 0.15915 within 0.0005
    find(raw, "title")["checks"] = [{"expr": "1 / (2 * pi)", "value": 0.158}]
    assert of(validate_scenario(raw), "calc")


def test_check_uses_variables_and_defs_at_the_moment_of_drawing():
    raw = cone()
    find(raw, "title")["checks"] = [{"expr": "h", "value": 0}]  # t = 0 at the start
    assert validate_scenario(raw).ok
    find(raw, "fast_slow")["checks"] = [{"expr": "h", "value": 3}]  # after the clock on t
    (err,) = of(validate_scenario(raw), "calc")
    assert "moving" in err.msg and "{{h}}" in err.msg


def test_sympy_is_exact():
    header = Header.model_validate(_with_consts(cone())["header"])
    env = Env(header, {"t": 0.0})
    assert env.value("0.1 + 0.2") == 0.3
    assert env.value("sqrt(b^2 - 4*a*c)") == 5
    assert env.value("if(a > 0, 1, 2) + clamp(7, 0, 5) + round(2.5)") == 9
    with pytest.raises(ValueError):
        env.value("sqrt(-1)")
    with pytest.raises(ValueError):
        env.value("1 / (a - 1)")


# --- Expected answers ---------------------------------------------------------------------------


def _answer(raw: dict, **answer) -> dict:
    raw["steps"][2]["question"]["answer"] = answer
    raw["steps"][2]["question"].pop("choices", None)
    return raw


def test_number_answer_consistency():
    report = validate_scenario(_answer(cone(), type="number", value=0.159, unit="pommes"))
    assert any("unknown unit" in e.msg for e in of(report, "answer"))
    report = validate_scenario(_answer(cone(), type="number", value=0.159, tol=0.1))
    assert any("more than half" in e.msg for e in of(report, "answer"))
    report = validate_scenario(_answer(cone(), type="number", value=0.2, expr="1 / (2 * pi)"))
    (err,) = of(report, "answer")
    assert "computed 0.159155" in err.msg and err.suggest == "set value to 0.159155"
    assert validate_scenario(_answer(cone(), type="number", value=0.16, expr="1/(2*pi)")).ok


def test_invalid_expression_answer_is_refused():
    report = validate_scenario(_answer(cone(), type="expr", value="x^ + 1"))
    assert not report.ok and report.errors[0].type == "schema"


def test_duplicate_choices():
    raw = cone()
    q = raw["steps"][2]["question"]
    q["choices"] = [q["choices"][0], " " + q["choices"][0].upper()]
    q["answer"] = {"type": "choice", "index": 1}
    assert any("are the same" in e.msg for e in of(validate_scenario(raw), "answer"))


@pytest.mark.parametrize(
    "unit", ["ft/min", "kN·m", "m/s^2", "cm²", "km/h", "€", "%", "mol/L", "kWh", "µs"]
)
def test_known_units(unit):
    assert unit_known(unit)


@pytest.mark.parametrize("unit", ["pommes", "m//s", "zz", ""])
def test_unknown_units(unit):
    assert not unit_known(unit)


def test_check_answer_number():
    half = NumberAnswer(type="number", value=0.5, unit="ft/min")
    for given in ("0,5", "1/2", "0.50", " 0,5 ft/min", "0.5ft/min"):
        assert check_answer(half, given).correct, given
    assert check_answer(half, "0,6").reason == "wrong"
    assert check_answer(half, "0,5 m").reason == "unit"
    assert check_answer(half, "beaucoup").reason == "unreadable"
    assert read_number("1 000,5 €") == (1000.5, "€")


def test_check_answer_expression():
    want = ExprAnswer(type="expr", value="x^2 - 1")
    for given in ("(x - 1)(x + 1)", "(x-1)*(x+1)", "x²-1", "-1 + x*x"):
        assert check_answer(want, given).correct, given
    assert not check_answer(want, "x^2 + 1").correct
    assert check_answer(want, "x^").reason == "unreadable"
    assert check_answer(ExprAnswer(type="expr", value="2*a*b"), "2ab").correct
    assert symbolic("sin(x)^2 + cos(x)^2").simplify() == 1


def test_check_answer_choice_and_text():
    choice = ChoiceAnswer(type="choice", index=1)
    assert check_answer(choice, "B").correct and check_answer(choice, 1).correct
    assert not check_answer(choice, "a)").correct
    assert check_answer(choice, "oui", choices=["non", "Oui"]).correct
    assert check_answer(TextAnswer(type="text", criteria=["juste"]), "…").correct is None


# --- Endpoint and command line ------------------------------------------------------------------

client = TestClient(app)


def test_endpoint_validates_the_cone():
    response = client.post("/scenario/valider", json=cone())
    assert response.status_code == 200
    body = response.json()
    assert body["ok"] is True and body["errors"] == [] and body["fixes"] == []
    assert body["scenario"]["header"]["title"] == _CONE["header"]["title"]
    assert body["dark"]["water"]["fill"].startswith("#")


def test_endpoint_reports_problems_with_200():
    raw = cone()
    raw["steps"][0]["id"] = "Bad Id"
    body = client.post("/scenario/valider", json=raw).json()
    assert body["ok"] is False and body["errors"][0]["type"] == "schema"


def test_endpoint_413_and_422():
    big = b'{"x": "' + b"a" * (513 * 1024) + b'"}'
    response = client.post("/scenario/valider", content=big)
    assert response.status_code == 413 and "512 KB" in response.json()["detail"]
    response = client.post("/scenario/valider", content=b"{not json")
    assert response.status_code == 422 and "invalid JSON" in response.json()["detail"]
    response = client.post("/scenario/valider", json=[1, 2])
    assert response.status_code == 422
    response = client.post("/scenario/valider-etape", json={"header": {}})
    assert response.status_code == 422


def test_step_endpoint():
    raw = cone()
    body = {"header": raw["header"], "previous": raw["steps"][:1], "step": raw["steps"][1]}
    response = client.post("/scenario/valider-etape", json=body)
    assert response.status_code == 200
    out = response.json()
    assert out["ok"] is True and out["step"]["id"] == "s2"
    body["step"] = dict(raw["steps"][1], id="zz")
    assert client.post("/scenario/valider-etape", json=body).json()["ok"] is False


def test_cli(tmp_path, capsys):
    assert cli(["valider", str(EXAMPLES / "cone.json")]) == 0
    assert capsys.readouterr().out.strip().startswith("ok:")
    raw = cone()
    find(raw, "h_val")["color"] = "#FFF59D"
    bad = tmp_path / "bad.json"
    bad.write_text(json.dumps(raw), encoding="utf-8")
    assert cli(["valider", str(bad)]) == 1
    assert "contrast" in capsys.readouterr().out
    assert cli(["valider", str(tmp_path / "missing.json")]) == 1
