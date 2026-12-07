"""S08l: automatic fixes of the figures (the code repairs instead of refusing)."""

from app.scenario.layout import FIGURE_FIT_MIN, FIGURE_MAX_H, FIGURE_MAX_W, Rect
from app.scenario.resolve import resolve_layout
from app.scenario.validate import validate_scenario

from .test_cahier import DOT, circle, figure, lesson, text


def label(el_id: str, words: str, at: dict, **kw) -> dict:
    el = {"type": "text", "id": el_id, "text": words, "size": "s", "at": at, **kw}
    return {"do": "draw", "el": el}


def el_of(report, el_id: str):
    for beat in report.scenario.steps[0].beats:
        for act in beat.do:
            el = getattr(act, "el", None)
            if el is not None and el.id == el_id:
                return el
            for item in getattr(el, "items", []) or []:
                if item.id == el_id:
                    return item
    raise KeyError(el_id)


def test_drawing_beyond_the_largest_figure_is_reduced_with_its_figure():
    # 700 x 640 of drawings: more than a column figure (600 x 560), less than 600/0.7
    big = {"type": "rect", "id": "r1", "x": 20, "y": 20, "w": 680, "h": 620}
    raw = lesson([text("a"), figure("f", [big, DOT], w=400, h=300, **{"with": "a"})])
    report = validate_scenario(raw)
    assert report.ok, report.errors
    fix = next(f for f in report.fixes if f.id == "f")
    assert "drawings reduced" in fix.msg
    fig = el_of(report, "f")
    assert FIGURE_FIT_MIN <= fig.fit < 1
    assert fig.w * fig.fit <= FIGURE_MAX_W and fig.h * fig.fit <= FIGURE_MAX_H
    assert fig.w >= 708 and fig.h >= 648  # the local frame holds the drawings
    layout = resolve_layout(report.scenario)
    f = layout["els"]["f"]
    assert f["scale"] == round(fig.fit, 4)  # the player reduces it from its first beat
    shown = Rect(*f["final"])
    assert shown.w <= FIGURE_MAX_W + 0.01 and shown.h <= FIGURE_MAX_H + 0.01


def test_drawing_too_large_even_reduced_stays_an_error():
    big = {"type": "rect", "id": "r1", "x": 10, "y": 10, "w": "x", "h": 100}
    raw = lesson(
        [text("a"), figure("f", [big, DOT], w=400, h=300)],
        [{"do": "animate", "var": "x", "to": 990, "dur": 2}],
        vars_=[{"name": "x", "init": 100, "min": 0, "max": 1000}],
    )
    report = validate_scenario(raw)
    assert not report.ok
    assert [e.type for e in report.errors] == ["out_of_figure"]


def test_reduced_figure_is_valid_again_as_written():
    big = {"type": "rect", "id": "r1", "x": 20, "y": 20, "w": 680, "h": 300}
    raw = lesson([text("a"), figure("f", [big, DOT], w=400, h=300)])
    fixed = validate_scenario(raw).scenario.model_dump(mode="json", by_alias=True)
    again = validate_scenario(fixed)
    assert again.ok and not again.fixes


def test_near_label_on_another_drawing_changes_side():
    items = [
        circle("c1", cx=200, cy=150, r=40),
        {"type": "rect", "id": "r1", "x": 140, "y": 205, "w": 120, "h": 60, "fill": "#AED6F1"},
    ]
    raw = lesson(
        [text("a"), figure("f", items), label("lbl", "cercle", {"near": "c1", "side": "below"})]
    )
    report = validate_scenario(raw)
    assert report.ok, report.errors
    fix = next(f for f in report.fixes if f.id == "lbl")
    assert "at.side: below ->" in fix.msg
    assert el_of(report, "lbl").at.side != "below"


def test_near_label_with_no_free_side_takes_a_larger_gap():
    # the circle is boxed in on all four sides at 20 px: only a larger gap gets out
    walls = [
        {"type": "rect", "id": "w1", "x": 140, "y": 88, "w": 120, "h": 10},
        {"type": "rect", "id": "w2", "x": 140, "y": 202, "w": 120, "h": 10},
        {"type": "rect", "id": "w3", "x": 138, "y": 120, "w": 10, "h": 60},
        {"type": "rect", "id": "w4", "x": 252, "y": 120, "w": 10, "h": 60},
    ]
    items = [circle("c1", cx=200, cy=150, r=40), *walls]
    raw = lesson(
        [
            text("a"),
            figure("f", items, w=500, h=380),
            label("lbl", "c", {"near": "c1", "side": "below"}),
        ]
    )
    report = validate_scenario(raw)
    assert report.ok, report.errors
    fix = next(f for f in report.fixes if f.id == "lbl")
    assert "at.gap: 16 ->" in fix.msg


def test_two_center_labels_touching_the_second_is_shifted():
    raw = lesson(
        [
            text("a"),
            figure("f", [circle("c1", cx=60, cy=60, r=20)]),
            label("l1", "première", {"center": [200, 150]}, **{"in": "f"}),
            label("l2", "seconde", {"center": [215, 160]}, **{"in": "f"}),
        ]
    )
    report = validate_scenario(raw)
    assert report.ok, report.errors
    assert [f.id for f in report.fixes] == ["l2"]
    assert "at.center: (215, 160) ->" in report.fixes[0].msg
    assert el_of(report, "l1").at.center == (200, 150)


def test_center_label_on_the_path_of_a_moving_drawing_leaves_its_band():
    raw = lesson(
        [
            text("a"),
            figure("f", [circle("ball", cx="x", cy=100, r=30)], w=500, h=300),
            label("lbl", "trajet", {"center": [250, 100]}, **{"in": "f"}),
        ],
        [{"do": "animate", "var": "x", "to": 450, "dur": 2}],
        vars_=[{"name": "x", "init": 40, "min": 40, "max": 450}],
    )
    report = validate_scenario(raw)
    assert report.ok, report.errors
    fix = next(f for f in report.fixes if f.id == "lbl")
    assert "at.center" in fix.msg
    cy = el_of(report, "lbl").at.center[1]
    assert cy > 130 or cy < 70  # out of the band 70..130 swept by the ball


def test_center_label_sticking_out_of_its_figure_comes_back_in():
    raw = lesson(
        [
            text("a"),
            figure("f", [circle("c1")]),
            label("lbl", "bord", {"center": [395, 150]}, **{"in": "f"}),
        ]
    )
    report = validate_scenario(raw)
    assert report.ok, report.errors
    assert el_of(report, "lbl").at.center[0] < 395
