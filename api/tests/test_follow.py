"""Figures that follow the text and a livelier camera (cahier, S08f)."""

import pytest

from app.scenario.layout import (
    BLOCK_GAP,
    CAHIER_W,
    VIEW_ZOOM_MAX,
    VIEW_ZOOM_OUT,
    CahierFlow,
    Rect,
    overview_view,
    section_view,
    shows,
    zoom_view,
)
from app.scenario.resolve import resolve_layout
from app.scenario.validate import validate_scenario
from tests.test_cahier import circle, figure, lesson, placed, text

VARS = [{"name": "t", "init": 0, "min": 0, "max": 10}]


def fig(el_id: str = "fig", h: float = 300, **kw) -> dict:
    """A figure whose circle moves with t (`with_`: the text it goes with)."""
    if "with_" in kw:
        kw["with"] = kw.pop("with_")
    return figure(el_id, [circle(f"{el_id}_c", cx="100 + 10 * t")], h=h, **kw)


def filler(n: int, prefix: str = "f") -> list[dict]:
    return [text(f"{prefix}{k}") for k in range(n)]


def animate() -> dict:
    return {"do": "animate", "var": "t", "to": 5, "dur": 1}


def y_of(p, fid: str) -> float:
    return p.fig_box(fid, len(p.about))


# --- Which figures a beat is about -----------------------------------------------------------
def test_a_figure_animated_far_above_glides_next_to_the_last_text():
    p = placed(lesson([text("t0"), fig(with_="t0")], filler(12), [animate()], vars_=VARS))
    assert p.about[2] == ["fig"]
    assert y_of(p, "fig").y == pytest.approx(p.boxes["f11"].y)
    assert p.figures["fig"].y == pytest.approx(p.boxes["t0"].y)  # its first place is kept


def test_a_live_value_of_its_variable_brings_the_figure_next_to_the_text():
    raw = lesson(
        [text("t0"), fig(with_="t0")], filler(12), [text("val", "t vaut {{t:1}}")], vars_=VARS
    )
    p = placed(raw)
    assert p.about[2] == ["fig"]
    assert y_of(p, "fig").y == pytest.approx(p.boxes["val"].y)


def test_a_text_without_its_variables_leaves_the_figure_in_place():
    p = placed(lesson([text("t0"), fig(with_="t0")], filler(12), [text("x")], vars_=VARS))
    assert p.about[2] == [] and "fig" not in p.glides


def test_drawing_in_a_figure_brings_it_down():
    draw_in = {"do": "draw", "el": circle("extra", cx=200, cy=200, r=20, **{"in": "fig"})}
    p = placed(lesson([text("t0"), fig(with_="t0")], filler(12), [text("t1"), draw_in], vars_=VARS))
    assert p.about[2] == ["fig"]
    assert y_of(p, "fig").y == pytest.approx(p.boxes["t1"].y)  # aligned on the block written


def test_pointing_at_a_figure_is_about_it():
    raw = lesson([text("t0"), fig(with_="t0")], [{"do": "point", "id": "fig_c"}], vars_=VARS)
    assert placed(raw).about[1] == ["fig"]


def test_a_text_the_figure_goes_with_is_about_it():
    from app.scenario.follow import Concern
    from app.scenario.models import Draw, Header

    header = Header.model_validate(lesson()["header"])
    c = Concern(header)
    c.figure("fig", "t9")
    act = Draw.model_validate(text("t9"))
    assert c.of_beat([act], ["fig"], {}) == ["fig"]


def test_an_erased_figure_never_follows():
    raw = lesson(
        [text("t0"), fig(with_="t0")],
        [{"do": "erase", "ids": ["fig"]}],
        filler(12),
        [animate()],
        vars_=VARS,
    )
    p = placed(raw)
    assert p.about[3] == [] and "fig" not in p.glides


# --- Only when needed, never up, stacked, never over another one -------------------------------
def test_a_figure_close_to_the_text_does_not_move():
    p = placed(lesson([text("t0"), fig(with_="t0")], filler(3), [animate()], vars_=VARS))
    assert p.about[2] == ["fig"] and "fig" not in p.glides


def test_a_figure_never_glides_up():
    flow = CahierFlow()
    flow.figure(400, 300, False, Rect(24, 2000, 900, 60), "low")
    assert flow.glide(["low"], Rect(24, 100, 900, 60)) == {}


def test_two_figures_are_stacked_in_drawing_order():
    raw = lesson(
        [text("t0"), fig("a", with_="t0"), fig("b")],
        filler(7),
        filler(7, "g"),
        [text("val", "t vaut {{t:1}}")],
        vars_=VARS,
    )
    p = placed(raw)
    a, b = y_of(p, "a"), y_of(p, "b")
    assert a.y == pytest.approx(p.boxes["val"].y)
    assert b.y == pytest.approx(a.bottom + BLOCK_GAP)


def test_a_new_figure_never_lands_on_one_that_glided():
    raw = lesson(
        [text("t0"), fig(with_="t0")],
        filler(12),
        [animate()],
        [text("t2"), figure("new", [circle("new_c")], **{"with": "t2"})],
        vars_=VARS,
    )
    p = placed(raw)
    moved = y_of(p, "fig")
    assert p.boxes["t2"].y < moved.bottom  # its text is next to the figure that came down
    assert p.figures["new"].y >= moved.bottom + BLOCK_GAP - 0.01
    assert p.height >= p.figures["new"].bottom


def test_a_large_figure_follows_under_the_text():
    raw = lesson(
        [text("t0"), fig(large=True, w=1200)], filler(12), [text("t1"), animate()], vars_=VARS
    )
    p = placed(raw)
    box = y_of(p, "fig")
    assert box.y == pytest.approx(p.boxes["t1"].bottom + BLOCK_GAP)
    assert p.height >= box.bottom


def test_the_player_gets_the_glides_the_final_place_and_the_height():
    raw = lesson([text("t0"), fig(with_="t0")], filler(12), [animate()], vars_=VARS)
    out = resolve_layout(validate_scenario(raw).scenario)
    f = out["els"]["fig"]
    assert f["glides"] == [{"step": "s1", "beat": "beats[2]", "y": pytest.approx(f["final"][1])}]
    assert f["box"][1] < f["final"][1]
    block = next(b for b in out["cahier"]["blocks"] if b["id"] == "fig")
    assert block["box"] == f["final"]
    assert out["cahier"]["height"] >= f["final"][1] + f["final"][3]


# --- Camera -----------------------------------------------------------------------------------
def zoom_of(view: list[float]) -> float:
    return CAHIER_W / view[2]


def test_a_beat_that_only_animates_one_figure_zooms_in_at_most_1_4():
    raw = lesson([text("t0"), fig(with_="t0", h=200)], [animate()], vars_=VARS)
    cams = resolve_layout(validate_scenario(raw).scenario)["cahier"]["camera"]
    cam = cams[1]
    assert cam.get("zoom") and 1 < zoom_of(cam["view"]) <= VIEW_ZOOM_MAX + 1e-6
    assert shows(Rect(*cam["view"]), Rect(*cam["focus"]))


def test_a_text_with_its_figures_is_seen_whole_zoomed_out_at_most_to_0_7():
    raw = lesson(
        [text("t0"), fig("a", with_="t0", h=500), fig("b", h=500)],
        filler(7),
        filler(7, "g"),
        [text("val", "t vaut {{t:1}}")],
        vars_=VARS,
    )
    out = resolve_layout(validate_scenario(raw).scenario)
    cam = out["cahier"]["camera"][3]
    assert VIEW_ZOOM_OUT - 1e-6 <= zoom_of(cam["view"]) < 1
    view = Rect(*cam["view"])
    assert shows(view, Rect(*out["els"]["val"]["box"]))  # the text first
    for f in ("a", "b"):
        assert shows(view, Rect(*out["els"][f].get("final", out["els"][f]["box"]))) or zoom_of(
            cam["view"]
        ) == pytest.approx(VIEW_ZOOM_OUT)


def test_overview_bounds_and_the_written_block_first():
    written = Rect(24, 5000, 900, 60)
    huge = Rect(24, 5000, 1552, 2400)  # cannot fit even at 0.7
    v = overview_view(huge, written)
    assert zoom_of([v.x, v.y, v.w, v.h]) == pytest.approx(VIEW_ZOOM_OUT)
    assert shows(v, written)
    small = Rect(24, 300, 900, 300)
    assert overview_view(small, small).w == CAHIER_W  # fits: a full-width view at zoom 1
    z = zoom_view(Rect(976, 300, 200, 150))
    assert z is not None and zoom_of([z.x, z.y, z.w, z.h]) <= VIEW_ZOOM_MAX + 1e-6


def test_the_end_of_each_section_steps_back_over_it():
    v = section_view(Rect(24, 100, 1552, 500))
    assert 0.7 - 1e-6 <= zoom_of([v.x, v.y, v.w, v.h]) <= 0.9 + 1e-6
    assert shows(v, Rect(24, 100, 1552, 500))
    tall = Rect(24, 100, 1552, 3000)
    v = section_view(tall)
    assert zoom_of([v.x, v.y, v.w, v.h]) == pytest.approx(VIEW_ZOOM_OUT)
    assert v.y + v.h > tall.bottom  # its end is shown


def test_cone_cahier_frames_each_block_with_its_figures():
    from tests.test_cahier import load

    report = validate_scenario(load("cone-cahier"))
    out = resolve_layout(report.scenario)
    cams = out["cahier"]["camera"]
    by = {(c["step"], c["beat"]): c for c in cams}
    for c in cams:
        assert VIEW_ZOOM_OUT - 1e-6 <= zoom_of(c["view"]) <= VIEW_ZOOM_MAX + 1e-6
    # the conclusion: the rate written, the cone and the graph next to it, in one view
    concl = Rect(*by[("s7", "beats[1]")]["view"])
    rate = Rect(*out["els"]["rate_val"]["box"])
    assert shows(concl, rate)
    for f in ("cone", "graphe"):
        assert shows(concl, Rect(*out["els"][f]["final"]))
        assert out["els"][f]["final"][1] >= rate.y - 0.01
    # a step back at the end of each of the 5 sections
    assert sum("overview" in c for c in cams) == 5
