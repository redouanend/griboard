"""Engines (S05c): tables, trees, flows, timelines, crowds, icon arrays; reveal by parts;
the extended stick figure; `near` on a symbol anchor; tilted titles."""

import copy
import json
from pathlib import Path

import pytest

from app.scenario import validate_header, validate_step
from app.scenario.engines import PAD_X, build, measure, number
from app.scenario.layout import Rect
from app.scenario.library import expand_symbol_def, library
from app.scenario.models import Group
from app.scenario.resolve import resolve_layout
from app.scenario.shapes import drawing_ink
from app.scenario.validate import validate_scenario

ROOT = Path(__file__).parents[1] / "app" / "scenario"


def load(path: str) -> dict:
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def showcase() -> dict:
    return load("vitrine/moteurs.json")


def case(engine_id: str) -> dict:
    for step in showcase()["steps"]:
        el = step["beats"][0]["do"][1]["el"]
        if el["id"] == engine_id:
            return copy.deepcopy(el)
    raise KeyError(engine_id)


def scenario(*actions_per_beat, board_zones=None) -> dict:
    """One step, one beat per list of actions."""
    beats = [{"say": "Voici.", "do": list(acts)} for acts in actions_per_beat]
    step = {"id": "s1", "kind": "explain", "board": {"id": "b1"}, "beats": beats}
    return {
        "header": {
            "version": 1,
            "lang": "fr",
            "title": "Test",
            "mode": "notion",
            "plan": [{"id": "s1", "title": "t", "kind": "explain", "dur": 10}],
        },
        "steps": [step],
    }


def draw(el, **kw):
    return {"do": "draw", "el": el, **kw}


def errors(raw) -> list[str]:
    report = validate_scenario(raw, fix=False)
    return [e.msg for e in report.errors]


# --- Layout: every showcase case and both examples are valid, without any fix ------------


def test_showcase_is_valid_without_fix():
    report = validate_scenario(showcase(), fix=False)
    assert report.ok, [e.to_dict() for e in report.errors]
    assert len(report.scenario.steps) >= 19


@pytest.mark.parametrize("name", ["probas", "histoire"])
def test_new_examples_are_valid_without_correction(name):
    report = validate_scenario(load(f"exemples/{name}.json"))
    assert report.ok, [e.to_dict() for e in report.errors]
    assert report.fixes == []


@pytest.mark.parametrize("name", ["probas", "histoire"])
def test_new_examples_validate_step_by_step(name):
    raw = load(f"exemples/{name}.json")
    header = validate_header(raw["header"])
    previous = []
    for step in raw["steps"]:
        previous.append(validate_step(step, header, previous))
    assert len(previous) == len(raw["steps"])


@pytest.mark.parametrize(
    "eid",
    [
        "tv",
        "tv2",
        "ts",
        "tg",
        "ar",
        "ar3",
        "org",
        "gr",
        "nn",
        "fl",
        "algo",
        "act",
        "py",
        "fr",
        "fr2",
        "fo",
        "fo2",
        "ic",
        "ic2",
    ],
)
def test_every_piece_is_inside_the_engine_and_tagged(eid):
    b = build(case(eid), "el")
    assert b is not None and b.els
    x0, y0, w, h = b.bbox()
    assert w > 0 and h > 0
    for el in b.els:
        assert el["id"].startswith(f"{eid}_")
        assert len(el["id"]) <= 32
        if el["type"] != "use":
            assert el["of"] == eid
    # every part is made of known pieces
    ids = {e["id"] for e in b.els}
    for part, pieces in b.parts.items():
        assert set(pieces) <= ids, part


def test_grid_columns_are_wide_enough_for_their_texts():
    b = build(case("tg"), "el")
    lines = {e["id"]: e for e in b.els if e["type"] == "group"}
    texts = [e for e in b.els if e["type"] == "text"]
    xs = sorted({it["x1"] for it in lines["tg_r0"]["items"] if it["x1"] == it["x2"]})
    for t in texts:
        cx = t["at"]["center"][0]
        w, _ = measure(t["text"], t["size"])
        col = next(i for i in range(len(xs) - 1) if xs[i] <= cx <= xs[i + 1])
        assert xs[col + 1] - xs[col] >= w + 2 * PAD_X - 0.01, t["text"]


def test_grid_totals_are_computed():
    b = build(case("tg"), "el")
    texts = {e["id"]: e["text"] for e in b.els if e["type"] == "text"}
    assert texts["tg_r5c0"] == "Total"
    assert texts["tg_r1c5"] == "50"  # 12 + 15 + 9 + 14
    assert texts["tg_r5c5"] == str(
        12 + 15 + 9 + 14 + 5 + 7 + 8 + 4 + 20 + 18 + 22 + 19 + 3 + 2 + 4 + 6
    )


def test_variation_arrows_follow_the_sign_of_the_derivative():
    b = build(case("tv"), "el")
    arrows = {e["id"]: e for e in b.els if e["type"] == "arrow"}
    down, up = arrows["tv_r2c2"], arrows["tv_r2c4"]
    assert down["y2"] > down["y1"] and up["y2"] < up["y1"]


def test_numbers_of_cells_and_branches():
    assert number("0,3") == pytest.approx(0.3)
    assert number("1/4") == pytest.approx(0.25)
    assert number("$\\frac{2}{3}$") == pytest.approx(2 / 3)
    assert number("30 %") == pytest.approx(0.3)
    assert number("$p$") is None


# --- Validation: inconsistent data is refused ----------------------------------------------


def test_probabilities_of_a_node_must_sum_to_one():
    el = case("ar")
    el["nodes"][2]["p"] = "0,6"
    assert any("sum to 0,9, not 1" in m for m in errors(scenario([draw(el)])))


def test_variation_arrows_contradicting_the_sign_are_refused():
    el = case("tv")
    el["var"]["trend"] = ["up", "up"]
    assert any("the arrow says up but f' is -" in m for m in errors(scenario([draw(el)])))
    el = case("tv")
    el["var"]["values"] = ["1", "3", "5"]  # goes up where f' < 0
    assert any("f goes down on interval 1" in m for m in errors(scenario([draw(el)])))


def test_sign_table_product_is_checked():
    el = case("ts")
    el["signs"][2]["signs"][1] = "-"
    assert any("the product row says" in m for m in errors(scenario([draw(el)])))


def test_timeline_dates_must_be_on_the_axis():
    el = case("fr")
    el["events"][0]["date"] = 1960
    assert any("out of the axis" in m for m in errors(scenario([draw(el)])))
    el = case("fr2")
    el["events"][1]["date"] = 1000  # inside the cut [600, 1400]
    assert any("inside the cut" in m for m in errors(scenario([draw(el)])))


def test_icon_array_counts_must_sum_to_n():
    el = case("ic2")
    el["groups"][0]["count"] = 31
    assert any("sum to 101, not n = 100" in m for m in errors(scenario([draw(el)])))


def test_a_local_id_clashing_with_a_part_is_refused():
    el = case("fr")
    el["periods"][0]["id"] = "reg1"
    assert any("also a part name" in m for m in errors(scenario([draw(el)])))


def test_a_beat_of_15_actions_is_split_into_beats_that_play():
    """S13o: no more « at most 12 actions per beat »: the beat is cut, the first part keeps
    the sentence, the next ones are silent; an engine (a table) is never cut."""
    acts = [draw(case("tv"))] + [{"do": "set", "var": "k", "value": i} for i in range(14)]
    raw = scenario(acts)
    raw["header"]["vars"] = [{"name": "k", "init": 0, "min": 0, "max": 20}]
    report = validate_scenario(raw, fix=False)
    assert report.ok, [e.msg for e in report.errors]
    beats = report.scenario.steps[0].beats
    assert [b.say for b in beats] == ["Voici.", "…"]
    assert [a.value for a in beats[1].do] == [11, 12, 13]  # 1 table + 11 sets, then 3 sets
    table = [a for a in beats[0].do if getattr(getattr(a, "el", None), "of", None) == "tv"]
    assert table and not [
        a for a in beats[1].do if getattr(getattr(a, "el", None), "of", None) == "tv"
    ]


def test_a_validated_lesson_sent_back_as_is_is_still_valid():
    """S13o: the cause of a stop of 04/12: the browser sends the steps already expanded to
    /scenario/preparer, where the pieces of an engine counted as written actions."""
    raw = showcase()
    first = validate_scenario(raw, fix=False)
    assert first.ok
    dumped = first.scenario.model_dump(mode="json", exclude_unset=True, by_alias=True)
    again = validate_scenario(dumped, fix=False)
    assert again.ok, [e.msg for e in again.errors][:3]
    assert len(again.scenario.steps[0].beats) == len(first.scenario.steps[0].beats)


# --- Reveal part by part --------------------------------------------------------------------


def _drawn_per_beat(raw) -> list[list[str]]:
    report = validate_scenario(raw, fix=False)
    assert report.ok, [e.to_dict() for e in report.errors]
    return [[a.el.id for a in beat.do if a.do == "draw"] for beat in report.scenario.steps[0].beats]


def test_tree_is_built_branch_by_branch():
    el = case("ar3")
    raw = scenario(
        [draw(el, parts=["o", "a", "b"])],
        [{"do": "reveal", "id": "ar3", "parts": ["aa", "ab"]}],
        [
            {"do": "reveal", "id": "ar3", "parts": ["ba", "bb"]},
            {"do": "highlight", "id": "ar3.to_bb"},
        ],
    )
    beats = _drawn_per_beat(raw)
    assert "ar3_a" in beats[0] and "ar3_aa" not in beats[0]
    assert set(beats[1]) == {"ar3_aa_e", "ar3_aa_p", "ar3_aa", "ar3_ab_e", "ar3_ab_p", "ar3_ab"}
    assert "ar3_bb_r" in beats[2]
    hl = [a.id for a in validate_scenario(raw).scenario.steps[0].beats[2].do if a.do == "highlight"]
    assert hl == ["ar3_b_e", "ar3_b_p", "ar3_bb_e", "ar3_bb_p"]


def test_a_cell_revealed_alone_brings_its_row_lines():
    raw = scenario(
        [draw(case("tg"), parts=["r0"])], [{"do": "reveal", "id": "tg", "parts": ["r1c2"]}]
    )
    beats = _drawn_per_beat(raw)
    assert beats[1] == ["tg_r1", "tg_r1c2"]


def test_unknown_part_and_reveal_elsewhere_are_errors():
    raw = scenario([draw(case("tg"), parts=["r9"])])
    assert any("unknown part 'r9'" in m for m in errors(raw))
    raw = scenario([{"do": "reveal", "id": "tg", "parts": ["r1"]}])
    assert any("no engine 'tg' drawn before" in m for m in errors(raw))


def test_text_near_an_engine_part_is_placed_next_to_its_box():
    note = {
        "type": "text",
        "id": "lab",
        "text": "ici",
        "size": "s",
        "at": {"near": "fl.ch", "side": "right"},
    }
    raw = scenario([draw(case("fl")), draw(note)])
    report = validate_scenario(raw, fix=False)
    assert report.ok, [e.to_dict() for e in report.errors]
    lay = resolve_layout(report.scenario)["els"]
    box = lay["lab"]["box"]
    ch = lay["fl_ch"]["box"]
    assert box[0] > ch[0] + ch[2]  # to the right of the box text "Chômage de masse"


def test_erase_a_whole_engine():
    raw = scenario([draw(case("fl"))], [{"do": "erase", "ids": ["fl"]}])
    report = validate_scenario(raw, fix=False)
    assert report.ok
    erased = report.scenario.steps[0].beats[1].do[0].ids
    assert "fl_c_b" in erased and "fl_a1_t" in erased


# --- Stick figure: every age, pose, expression, state and accessory draws in its box --------

PERSON = library()["personnage"]


@pytest.mark.parametrize("param", ["age", "sexe", "posture", "expression", "etat", "accessoire"])
def test_every_choice_of_the_stick_figure_draws_in_its_box(param):
    choices = PERSON["params"][param]["choices"]
    assert (
        len(choices)
        >= {"age": 6, "sexe": 2, "posture": 7, "expression": 10, "etat": 6, "accessoire": 16}[param]
    )
    box = Rect(-45, -140, 90, 146)  # around the feet origin, a raised sign included
    for value in choices:
        group = expand_symbol_def(PERSON, {param: value})
        assert len(group["items"]) <= 32, value
        g = Group.model_validate(group)
        ink = drawing_ink(g, lambda v: float(v), lambda _: None)
        b = ink.bbox
        assert box.x <= b.x and b.right <= box.right and box.y <= b.y and b.bottom <= box.bottom, (
            value,
            b,
        )


def test_text_near_a_symbol_anchor_point():
    raw = load("exemples/histoire.json")
    report = validate_scenario(raw)
    roi = report.scenario.steps[1].beats[0].do[2].el
    assert roi.at.near == "roi" and roi.at.box is not None and roi.at.box[2:] == (0, 0)


def test_title_is_tilted_and_its_rotated_box_is_checked():
    report = validate_scenario(load("exemples/probas.json"))
    lay = resolve_layout(report.scenario)["els"]["title"]
    assert lay["tilt"][0] < 0 and lay["tilt"][1] < 0


# --- S07b: engine errors are never lost ---------------------------------------------------


def test_flow_gap_below_its_bound_is_reported_at_the_field():
    el = case("algo")
    el["gap"] = 20
    first, second = el["boxes"][0]["id"], el["boxes"][1]["id"]
    raw = scenario([draw(el, parts=[first])], [{"do": "reveal", "id": "algo", "parts": [second]}])
    report = validate_scenario(raw, fix=False)
    msgs = [str(e) for e in report.errors]
    # the error is on the field, not "no engine 'algo' drawn before" at the next use
    assert msgs == [
        "schema  []: steps[0].beats[0].do[0].el.gap: Input should be greater than or equal to 30"
    ], msgs
