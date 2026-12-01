"""Figures that stay in place, the camera that goes to see them, figures that evolve with a text
(cahier, S08f, S08f2)."""

import pytest

from app.scenario.layout import (
    BLOCK_GAP,
    CAHIER_W,
    FULL_COL,
    ROW_GAP,
    ROW_SCALE_MIN,
    VIEW_ZOOM_MAX,
    VIEW_ZOOM_OUT,
    WIDE_COL,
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
LIVE = "t vaut {{t:1}}"


def fig(el_id: str = "fig", h: float = 300, **kw) -> dict:
    """A figure whose circle moves with t (`with_`: the text it goes with)."""
    if "with_" in kw:
        kw["with"] = kw.pop("with_")
    return figure(el_id, [circle(f"{el_id}_c", cx="100 + 10 * t")], h=h, **kw)


def filler(n: int, prefix: str = "f") -> list[dict]:
    return [text(f"{prefix}{k}") for k in range(n)]


def animate() -> dict:
    return {"do": "animate", "var": "t", "to": 5, "dur": 1}


def y_of(p, fid: str) -> Rect:
    return p.fig_box(fid, len(p.about))


def cameras(raw: dict) -> tuple[dict, list[dict]]:
    out = resolve_layout(validate_scenario(raw).scenario)
    return out, out["cahier"]["camera"]


def zoom_of(view: list[float]) -> float:
    return CAHIER_W / view[2]


# --- Figures stay in place: the camera goes to see them, then comes back ---------------------
def test_animating_a_figure_alone_leaves_it_in_place_and_the_camera_goes_to_it():
    raw = lesson([text("t0"), fig(with_="t0")], filler(12), [animate()], [text("t9")], vars_=VARS)
    p = placed(raw)
    assert p.about[2] == ["fig"] and p.evolve[2] == [] and "fig" not in p.glides
    out, cams = cameras(raw)
    fig_box = Rect(*out["els"]["fig"]["box"])
    assert cams[2]["figures"] == ["fig"] and shows(Rect(*cams[2]["view"]), fig_box)
    back = Rect(*cams[3]["view"])  # the next text brings it back
    assert shows(back, Rect(*out["els"]["t9"]["box"])) and not cams[3].get("zoom")


def test_pointing_at_a_figure_far_above_goes_there_and_back():
    raw = lesson(
        [text("t0"), fig(with_="t0", h=200)],
        filler(7),
        filler(7, "g"),
        [{"do": "point", "id": "fig_c"}],
        [text("t9")],
        vars_=VARS,
    )
    p = placed(raw)
    assert p.about[3] == ["fig"] and "fig" not in p.glides
    out, cams = cameras(raw)
    there = cams[3]
    assert there.get("zoom") and zoom_of(there["view"]) <= VIEW_ZOOM_MAX + 1e-6
    assert shows(Rect(*there["view"]), Rect(*out["els"]["fig"]["box"]))
    assert cams[4]["view"][1] > there["view"][1] + 400  # back down to write


def test_drawing_in_a_far_figure_while_writing_shows_it_first():
    draw_in = {"do": "draw", "el": circle("extra", cx=200, cy=200, r=20, **{"in": "fig"})}
    raw = lesson(
        [text("t0"), fig(with_="t0")], filler(7), filler(7, "g"), [draw_in, text("t1")], vars_=VARS
    )
    p = placed(raw)
    assert p.about[3] == ["fig"] and "fig" not in p.glides  # it stays in place
    out, cams = cameras(raw)
    cam = cams[3]
    assert shows(Rect(*cam["view"]), Rect(*out["els"]["t1"]["box"]))
    assert shows(Rect(*cam["look"]), Rect(*out["els"]["fig"]["box"]))  # first, the figure


def test_a_live_value_written_without_animation_leaves_the_figure_in_place():
    raw = lesson([text("t0"), fig(with_="t0")], filler(12), [text("val", LIVE)], vars_=VARS)
    p = placed(raw)
    assert p.about[2] == ["fig"] and p.evolve[2] == [] and "fig" not in p.glides


def test_a_text_without_its_variables_leaves_the_figure_in_place():
    p = placed(lesson([text("t0"), fig(with_="t0")], filler(12), [text("x")], vars_=VARS))
    assert p.about[2] == [] and "fig" not in p.glides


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


# --- Simultaneous evolution: the figure comes next to the text -------------------------------
def test_a_live_value_written_while_animating_brings_the_figure_next_to_it():
    raw = lesson(
        [text("t0"), fig(with_="t0")], filler(12), [text("val", LIVE), animate()], vars_=VARS
    )
    p = placed(raw)
    assert p.evolve[2] == ["fig"]
    assert y_of(p, "fig").y == pytest.approx(p.boxes["val"].y)
    assert p.figures["fig"].y == pytest.approx(p.boxes["t0"].y)  # its first place is kept


def test_a_text_written_while_animating_is_an_evolution_too():
    raw = lesson([text("t0"), fig(with_="t0")], filler(12), [text("t1"), animate()], vars_=VARS)
    p = placed(raw)
    assert p.evolve[2] == ["fig"]
    assert y_of(p, "fig").y == pytest.approx(p.boxes["t1"].y)


def test_a_visible_live_value_that_changes_is_seen_with_the_figure():
    raw = lesson(
        [text("t0"), fig(with_="t0")], [text("val", LIVE)], filler(12), [animate()], vars_=VARS
    )
    p = placed(raw)
    assert p.evolve[3] == ["fig"] and p.changing[3] == ["val"]
    assert "fig" not in p.glides  # the value and the figure already fit one view
    out, cams = cameras(raw)
    view = Rect(*cams[3]["view"])
    assert shows(view, Rect(*out["els"]["val"]["box"])) and shows(view, y_of(p, "fig"))


def test_an_erased_figure_never_follows():
    raw = lesson(
        [text("t0"), fig(with_="t0")],
        [{"do": "erase", "ids": ["fig"]}],
        filler(12),
        [text("t1"), animate()],
        vars_=VARS,
    )
    p = placed(raw)
    assert p.about[3] == [] and "fig" not in p.glides


def test_a_figure_close_to_the_text_does_not_move():
    raw = lesson([text("t0"), fig(with_="t0")], filler(3), [text("t1"), animate()], vars_=VARS)
    p = placed(raw)
    assert p.evolve[2] == ["fig"] and "fig" not in p.glides


def test_a_figure_never_glides_up():
    flow = CahierFlow()
    flow.figure(400, 300, False, Rect(24, 2000, 900, 60), "low")
    assert flow.glide(["low"], Rect(24, 100, 900, 60)) == {}


def test_two_small_figures_are_stacked_in_drawing_order():
    raw = lesson(
        [text("t0"), fig("a", with_="t0"), fig("b")],
        filler(7),
        filler(7, "g"),
        [text("val", LIVE), animate()],
        vars_=VARS,
    )
    p = placed(raw)
    a, b = y_of(p, "a"), y_of(p, "b")
    assert a.y == pytest.approx(p.boxes["val"].y)
    assert b.y == pytest.approx(a.bottom + BLOCK_GAP) and a.x == b.x  # stacked: no row


def test_figures_too_tall_to_stack_go_side_by_side_in_a_row():
    raw = lesson(
        [text("t0"), fig("a", with_="t0", h=500), fig("b", h=450)],
        filler(7),
        filler(7, "g"),
        [text("val", LIVE), animate()],
        [text("after")],
        vars_=VARS,
    )
    p = placed(raw)
    a, b, val = y_of(p, "a"), y_of(p, "b"), p.boxes["val"]
    # S08n: next to the text, on figures + marge, when they fit there
    assert a.y == b.y == pytest.approx(val.y)
    assert a.x == WIDE_COL[0] and b.x == pytest.approx(a.right + ROW_GAP)  # drawing order
    assert b.right <= WIDE_COL[0] + WIDE_COL[1] + 0.5
    assert p.fig_scale("a", 99) == 1 and b.bottom - val.y <= 780 + 0.01  # fits one view
    assert p.boxes["after"].y == pytest.approx(val.bottom + BLOCK_GAP)  # `calculs` goes on


def test_a_row_too_wide_next_to_the_text_goes_full_width_under_it():
    raw = lesson(
        [text("t0"), fig("a", with_="t0", h=500), fig("b", h=450), fig("c", h=300)],
        filler(7),
        filler(7, "g"),
        [text("val", LIVE), animate()],
        [text("after")],
        vars_=VARS,
    )
    p = placed(raw)
    a, b, val = y_of(p, "a"), y_of(p, "b"), p.boxes["val"]
    assert a.y == b.y >= val.bottom + BLOCK_GAP - 0.01  # under the block in progress
    assert a.x == FULL_COL[0] and b.x == pytest.approx(a.right + ROW_GAP)
    assert p.boxes["after"].y >= max(a.bottom, b.bottom)  # the next block goes under the row


def test_a_row_is_reduced_by_one_factor_never_below_0_75():
    big = dict(w=600, h=560)
    raw = lesson(
        [text("t0"), fig("a", with_="t0", **big), fig("b", **big), fig("c", **big)],
        filler(7),
        filler(7, "g"),
        [text("val", LIVE), animate()],
        vars_=VARS,
    )
    p = placed(raw)
    scales = {p.fig_scale(f, 99) for f in "abc"}
    assert len(scales) == 1
    s = scales.pop()
    assert ROW_SCALE_MIN - 1e-9 <= s < 1
    boxes = [y_of(p, f) for f in "abc"]
    assert all(bx.w == pytest.approx(600 * s) and bx.h == pytest.approx(560 * s) for bx in boxes)
    assert boxes[-1].right <= FULL_COL[0] + FULL_COL[1] + 0.5  # inside the notebook
    out = resolve_layout(validate_scenario(raw).scenario)
    g = out["els"]["c"]["glides"][-1]
    assert g["scale"] == pytest.approx(s, abs=1e-3) and out["els"]["c"]["scale"] == g["scale"]


def test_a_row_too_wide_even_at_0_75_goes_on_two_lines():
    flow = CahierFlow()
    t = flow.text((300, 60))
    for k in range(4):
        flow.figure(560, 560, False, t, f"f{k}")
    anchor = flow.text((300, 60))
    moved = flow.row([f"f{k}" for k in range(4)], anchor)
    assert {flow.scale[f] for f in moved} == {ROW_SCALE_MIN}
    assert max(b.right for b in moved.values()) <= FULL_COL[0] + FULL_COL[1] + 0.5
    assert len({b.y for b in moved.values()}) == 2


def test_a_new_figure_never_lands_on_one_that_moved():
    raw = lesson(
        [text("t0"), fig(with_="t0")],
        filler(12),
        [text("t1"), animate()],
        [text("t2"), figure("new", [circle("new_c")], **{"with": "t2"})],
        vars_=VARS,
    )
    p = placed(raw)
    moved = y_of(p, "fig")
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


def test_the_player_gets_the_moves_the_final_place_and_the_height():
    raw = lesson([text("t0"), fig(with_="t0")], filler(12), [text("t1"), animate()], vars_=VARS)
    out = resolve_layout(validate_scenario(raw).scenario)
    f = out["els"]["fig"]
    final = f["final"]
    assert f["glides"] == [
        {"step": "s1", "beat": "beats[2]", "x": final[0], "y": pytest.approx(final[1]), "scale": 1}
    ]
    assert f["box"][1] < final[1]
    block = next(b for b in out["cahier"]["blocks"] if b["id"] == "fig")
    assert block["box"] == final
    assert out["cahier"]["height"] >= final[1] + final[3]


# --- Camera -----------------------------------------------------------------------------------
def test_a_beat_that_only_animates_one_figure_zooms_in_at_most_1_4():
    raw = lesson([text("t0"), fig(with_="t0", h=200)], [animate()], vars_=VARS)
    cam = cameras(raw)[1][1]
    assert cam.get("zoom") and 1 < zoom_of(cam["view"]) <= VIEW_ZOOM_MAX + 1e-6
    assert shows(Rect(*cam["view"]), Rect(*cam["focus"]))


def test_a_text_with_the_figures_that_evolve_with_it_is_seen_whole():
    raw = lesson(
        [text("t0"), fig("a", with_="t0", h=500), fig("b", h=500)],
        filler(7),
        filler(7, "g"),
        [text("val", LIVE), animate()],
        vars_=VARS,
    )
    out, cams = cameras(raw)
    cam = cams[3]
    assert cam["figures"] == ["a", "b"]
    view = Rect(*cam["view"])
    assert VIEW_ZOOM_OUT - 1e-6 <= zoom_of(cam["view"]) <= 1
    assert shows(view, Rect(*out["els"]["val"]["box"]))
    for f in ("a", "b"):
        assert shows(view, Rect(*out["els"][f]["final"]))


def test_one_beat_ahead_the_camera_already_shows_the_next_figure():
    raw = lesson(
        [text("t0"), fig(with_="t0", h=300)],
        filler(6),
        [text("t1")],
        [{"do": "point", "id": "fig_c"}],
        vars_=VARS,
    )
    out, cams = cameras(raw)
    cam = cams[2]  # writes t1; the next beat points at the figure
    view = Rect(*cam["view"])
    assert zoom_of(cam["view"]) >= VIEW_ZOOM_OUT - 1e-6
    assert shows(view, Rect(*out["els"]["t1"]["box"]))
    assert shows(view, Rect(*out["els"]["fig"]["box"]))
    # too far: not shown ahead (it would need more than 0.85), the camera goes at that beat
    far = lesson(
        [text("t0"), fig(with_="t0", h=300)],
        filler(8),
        filler(8, "g"),
        [text("t1")],
        [{"do": "point", "id": "fig_c"}],
        vars_=VARS,
    )
    out, cams = cameras(far)
    assert not shows(Rect(*cams[3]["view"]), Rect(*out["els"]["fig"]["box"]))
    assert shows(Rect(*cams[4]["view"]), Rect(*out["els"]["fig"]["box"]))


def test_overview_bounds_and_the_written_block_first():
    written = Rect(24, 5000, 900, 60)
    huge = Rect(24, 5000, 1552, 2400)  # cannot fit even at 0.85
    v = overview_view(huge, written)
    assert zoom_of([v.x, v.y, v.w, v.h]) == pytest.approx(VIEW_ZOOM_OUT)
    assert shows(v, written)
    small = Rect(24, 300, 900, 300)
    assert overview_view(small, small).w == CAHIER_W  # fits: a full-width view at zoom 1
    z = zoom_view(Rect(976, 300, 200, 150))
    assert z is not None and zoom_of([z.x, z.y, z.w, z.h]) <= VIEW_ZOOM_MAX + 1e-6


def test_never_zoomed_out_past_0_85_the_written_block_then_a_look():
    """S08m (02-cone at 0.7: tiny text): a text with figures that fit only between 0.7 and
    0.85 is shown alone at 0.85 at most; the camera goes to see the figures (look)."""
    assert VIEW_ZOOM_OUT == pytest.approx(0.85)
    written = Rect(24, 1400, 600, 60)
    focus = Rect(24, 400, 1552, 1060)  # fits at ≈ 0.75 only
    v = overview_view(focus, written)
    assert zoom_of([v.x, v.y, v.w, v.h]) == pytest.approx(VIEW_ZOOM_OUT)
    assert shows(v, written) and not shows(v, focus)
    # the section step back stops there too
    s = section_view(focus)
    assert zoom_of([s.x, s.y, s.w, s.h]) == pytest.approx(VIEW_ZOOM_OUT)


def test_the_end_of_each_section_steps_back_over_it():
    v = section_view(Rect(24, 100, 1552, 500))
    assert VIEW_ZOOM_OUT - 1e-6 <= zoom_of([v.x, v.y, v.w, v.h]) <= 0.9 + 1e-6
    assert shows(v, Rect(24, 100, 1552, 500))
    tall = Rect(24, 100, 1552, 3000)
    v = section_view(tall)
    assert zoom_of([v.x, v.y, v.w, v.h]) == pytest.approx(VIEW_ZOOM_OUT)
    assert v.y + v.h > tall.bottom  # its end is shown


# --- cone-cahier --------------------------------------------------------------------------------
def test_cone_cahier_figures_stay_put_until_the_water_rises_with_its_value():
    from tests.test_cahier import load

    report = validate_scenario(load("cone-cahier"))
    assert report.ok and not report.fixes
    out = resolve_layout(report.scenario)
    cams = out["cahier"]["camera"]
    by = {(c["step"], c["beat"]): c for c in cams}
    els = out["els"]
    for c in cams:
        assert VIEW_ZOOM_OUT - 1e-6 <= zoom_of(c["view"]) <= VIEW_ZOOM_MAX + 1e-6
    # "Ouvrons le robinet": the cone stays in place and is whole in the view with h = ...
    robinet = Rect(*by[("s2", "beats[0]")]["view"])
    assert shows(robinet, Rect(*els["cone"]["box"])) and shows(robinet, Rect(*els["h_val"]["box"]))
    # the cone moves only when the clock makes h = ... change: side by side with the graph
    # (S08n: this older example's 600-wide figures are shown at the zone's 560 from the start)
    glides = {
        f: [g for g in els[f]["glides"] if [g["x"], g["y"]] != els[f]["box"][:2]]
        for f in ("cone", "graphe")
    }
    moves = {f: [(g["step"], g["beat"]) for g in glides[f]] for f in ("cone", "graphe")}
    assert moves["cone"] == moves["graphe"] == [("s2", "beats[2]"), ("s7", "beats[1]")]
    first = {f: glides[f][0] for f in ("cone", "graphe")}
    assert first["cone"]["y"] == first["graphe"]["y"] and first["cone"]["x"] < first["graphe"]["x"]
    regarde = by[("s2", "beats[2]")]
    view = Rect(*regarde["view"])
    assert regarde["figures"] == ["cone", "graphe"] and shows(view, Rect(*els["h_val"]["box"]))
    for f in ("cone", "graphe"):
        g = first[f]
        size = els[f]["box"][2:]
        assert shows(view, Rect(g["x"], g["y"], size[0] * g["scale"], size[1] * g["scale"]))
    # the conclusion: the rate written, the cone and the graph next to it, in one view
    concl = Rect(*by[("s7", "beats[1]")]["view"])
    rate = Rect(*els["rate_val"]["box"])
    assert shows(concl, rate)
    for f in ("cone", "graphe"):
        assert shows(concl, Rect(*els[f]["final"]))
    # a step back at the end of each of the 5 sections
    assert sum("overview" in c for c in cams) == 5
