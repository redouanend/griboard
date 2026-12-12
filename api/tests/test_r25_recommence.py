"""R25 (test of 11/12, « Recommence la vallée »): the page « Ta question » uses its wide part, a
text never goes out of its card or zone, « recommence <élément> » is a direct order, and a
farewell (« Bon sport ! ») never ends what the tutor writes or says. Layout and code only: no
model, no paid call."""

import json

import pytest

from app.generation import orders
from app.scenario import validate_scenario as check_scenario
from app.scenario.layout import (
    ANNEX_X0,
    ASIDE_TEXT_W,
    FIGURE_COL,
    MARGE_COL,
    TEXT_COL,
    TEXT_PAD,
)
from app.scenario.resolve import resolve_layout
from app.scenario.validate import _Pass, _Shared
from tests.test_t4_zones import lesson, section, text

LONG_ASIDE = "Ok, on reprend, je te réécris la vallée tout entière, avec sa pente nulle en bas."


def _laid(raw: dict) -> tuple[_Pass, dict]:
    scenario = check_scenario(raw)
    return _Pass(scenario, 0, _Shared()), resolve_layout(scenario)


def _widest(out: dict) -> float:
    rows = out.get("lines") or [line for item in out.get("items", []) for line in item["lines"]]
    return max(line["w"] for line in rows)


@pytest.mark.parametrize(
    ("zone", "width"),
    [("aparte", ASIDE_TEXT_W), ("visuel", FIGURE_COL[1]), (None, TEXT_COL[1])],
)
def test_a_text_is_wrapped_in_the_width_of_its_zone(zone, width):
    kw = {"zone": zone} if zone else {}
    p, laid = _laid(lesson([[section("1. Début"), text("a", LONG_ASIDE * 2, **kw)]]))
    out = laid["els"]["a"]
    assert _widest(out) <= width - 2 * TEXT_PAD + 0.5, (zone, _widest(out))
    assert len(out["lines"]) >= 2
    if zone == "aparte":  # inside its card
        card = p.aside_cards["a"]
        box = p.boxes["a"]
        assert card.x <= box.x and box.x + _widest(out) <= card.right
        assert box.bottom <= card.bottom + 0.5


def test_an_aside_list_by_zone_is_wrapped_in_its_card_too():
    item = "La bille s'arrête là où la pente est nulle, tout en bas de la vallée."
    el = {"do": "draw", "el": {"type": "list", "id": "l", "items": [item], "zone": "aparte"}}
    _, laid = _laid(lesson([[section("1. Début"), el]]))
    assert _widest(laid["els"]["l"]) <= ASIDE_TEXT_W - 2 * TEXT_PAD + 0.5


def _with_mini(blocks: list[dict]) -> dict:
    raw = lesson([[section("1. Début"), text("a", "La vallée : une parabole.")]])
    raw["header"]["plan"].append({"id": "q1", "title": "Ta question", "kind": "explain", "dur": 10})
    raw["steps"].append({"id": "q1", "kind": "explain", "beats": [{"say": "Voilà.", "do": blocks}]})
    return raw


NOTE = {
    "do": "draw",
    "el": {
        "type": "note",
        "id": "q1_n",
        "title": "La vallée",
        "lines": ["Une parabole en U. Son point le plus bas : la pente y vaut zéro."],
        "sketch": [{"type": "circle", "id": "q1_d", "cx": 60, "cy": 40, "r": 6}],
    },
}


def test_an_answer_zone_writes_in_its_wide_part_not_in_the_narrow_column():
    p, laid = _laid(
        _with_mini(
            [
                text("q1_t", "Recommencer la vallée", bold=True, zone="aparte"),
                text("q1_u", LONG_ASIDE, zone="aparte"),
                NOTE,
                text("q1_v", "La bille s'arrête là où la **pente est nulle**.", aside=True),
            ]
        )
    )
    assert laid["cahier"]["annexes"], "the mini-step has its answer zone"
    for eid in ("q1_t", "q1_u", "q1_v"):
        box = p.boxes[eid]
        assert box.x == ANNEX_X0 + TEXT_COL[0], (eid, box)  # the wide left part
        assert _widest(laid["els"][eid]) <= TEXT_COL[1] - 2 * TEXT_PAD + 0.5
        assert eid not in p.aside_cards
    note = p.notes["q1_n"]
    assert note.x == ANNEX_X0 + FIGURE_COL[0] and note.w > MARGE_COL[1]  # in `visuel`


def test_a_real_aside_stays_an_aside_on_an_answer_zone():
    p, _ = _laid(
        _with_mini(
            [
                text("q1_t", "La pente est nulle en bas de la vallée."),
                text("q1_r", "Rappel : pente = dérivée.", zone="aparte"),
                NOTE,  # R27: `visuel` holds something: the aside stays in its card
            ]
        )
    )
    assert p.boxes["q1_t"].x == ANNEX_X0 + TEXT_COL[0]
    assert p.boxes["q1_r"].x >= ANNEX_X0 + MARGE_COL[0]  # beside a text of `fil`: a real aside


def test_an_old_lesson_keeps_its_aside_on_an_answer_zone():
    raw = _with_mini([text("q1_u", "Rappel.", aside=True)])
    del raw["header"]["quatre_zones"]
    p, _ = _laid(raw)
    assert p.boxes["q1_u"].x >= ANNEX_X0 + MARGE_COL[0]


# --- « recommence la vallée »: a direct order, never a page « Ta question » --------------------

FIXTURE = json.loads(
    (__import__("pathlib").Path(__file__).parent / "fixtures" / "ordres.json").read_text("utf-8")
)["cas"]


@pytest.mark.parametrize(
    ("said", "target"),
    [
        ("Recommence la vallée", "vallee"),
        ("Réécris-moi la vallée s'il te plaît", "vallee"),
        ("Redessine la courbe", "courbe"),
        ("Refais le tableau de valeurs", "tableau de valeurs"),
    ],
)
def test_recommence_an_element_is_a_direct_order(said, target):
    assert orders.match(said) == {"ordre": "redessiner", "cible": target}


@pytest.mark.parametrize(
    "said",
    [
        "Pourquoi on recommence ?",
        "Refais-le autrement",
        "Refais un exemple",
        "Refais la vallée avec un autre exemple",
        "Ne recommence pas la vallée",
    ],
)
def test_a_question_or_a_new_request_stays_for_the_tutor(said):
    assert orders.match(said) is None


def test_the_shared_table_holds_the_new_cases():
    names = [c["ordre"] for c in FIXTURE]
    assert names.count("redessiner") >= 5
    assert any(c["texte"] == "Pourquoi on recommence ?" and c["ordre"] is None for c in FIXTURE)


from tests.test_judge import client, start  # noqa: E402, F401 - fixture
from tests.test_r19_ordres import _order  # noqa: E402


def test_route_redraw_without_the_model(client) -> None:  # noqa: F811
    sid = start(client)
    for after in ("s1", "s2"):
        client.post(f"/generation/fil/{sid}/suite", json={"after": after})
    out = _order(client, sid, "Recommence la vallée", "s2", tour=1, delai_ms=90)
    # the browser plays the element again in place; found none: the step being played
    assert out == {"type": "ordre", "ordre": "redessiner", "cible": "vallee", "revenir": "s2"}
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    assert cost["ordres_par_nom"] == {"redessiner": 1}
    assert cost["interventions_modele"] == 0 and cost["exchanges"] == 0


def test_each_tutor_confirms_a_redraw_in_three_ways():
    from app.voice.tutors import SITUATIONS, get_tutors

    assert "recommence" in SITUATIONS
    for tutor in get_tutors().tutors.values():
        assert len(tutor.relances["recommence"]) == 3, tutor.id


# --- « Bon sport ! »: never in what the tutor writes or says ---------------------------------


def test_no_cached_phrase_says_a_farewell():
    import re

    from app.generation.judge import _FAREWELL
    from app.voice.tutors import get_tutors

    for tutor in get_tutors().tutors.values():
        for key, phrases in [*tutor.relances.items(), ("presentation", (tutor.presentation,))]:
            for phrase in phrases:
                assert "sport" not in phrase.lower(), (tutor.id, key, phrase)
                assert not re.search(_FAREWELL, phrase, re.IGNORECASE), (tutor.id, key, phrase)


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        (
            "Ok, on reprend, je te réécris la vallée. Bon sport !",
            "Ok, on reprend, je te réécris la vallée.",
        ),
        ("Bonne journée ! La pente est nulle en bas.", "La pente est nulle en bas."),
        ("Voilà, à bientôt !", "Voilà, à bientôt !"),  # not a sentence of its own: kept
        ("La bonne chance de gagner vaut 1/2.", "La bonne chance de gagner vaut 1/2."),
        ("Bon courage pour la suite, on continue.", "Bon courage pour la suite, on continue."),
    ],
)
def test_a_farewell_sentence_is_taken_out(text, kept):
    from app.generation.judge import no_praise

    assert no_praise(text) == kept


def test_a_mini_step_writes_no_farewell_on_the_board():
    from app.generation.fil import _without_praise
    from app.scenario.models import Step

    step = Step.model_validate(
        {
            "id": "q1",
            "kind": "explain",
            "beats": [
                {
                    "say": "Je te réécris la vallée. Bon sport !",
                    "do": [
                        {
                            "do": "draw",
                            "el": {
                                "type": "text",
                                "id": "q1_t",
                                "text": "Ok, on reprend, je te réécris la vallée. Bon sport !",
                            },
                        }
                    ],
                }
            ],
        }
    )
    beat = _without_praise(step).beats[0]
    assert beat.say == "Je te réécris la vallée."
    assert beat.do[0].el.text == "Ok, on reprend, je te réécris la vallée."
