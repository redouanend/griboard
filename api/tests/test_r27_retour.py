"""R27 (test of 12/12, `docs/retours/essai-1212/RETOURS.md`): « retourne à l'étape N » counts the
steps as the board numbers them (the mini-steps of the interventions aside), and a new programme
goes on with the board's numbering, another notion too. Code only: no model, no paid call."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

from app.generation.fil import board_number
from app.generation.presented import present
from app.generation.settle import step_asked
from app.routes.generation import _step_ahead, _step_back
from app.scenario.models import PlanItem
from tests.test_judge import client, start  # noqa: F401 - fixture

# the plan of the test of 12/12: a question answered on the board (q1, the rest of s1 cut: q1t),
# an example asked on a block of s2 (q2)
PLAN = [
    ("s1", "Une vitesse qui change"),
    ("q1", "Ta question"),
    ("q1t", "Suite"),
    ("s2", "La pente en un point"),
    ("q2", "Montre un exemple"),
    ("s3", "La dérivée"),
    ("s4", "À toi"),
]


def _session(plan=PLAN):
    items = [PlanItem(id=i, title=t, kind="explain", dur=10) for i, t in plan]
    return SimpleNamespace(header=SimpleNamespace(plan=items), numbering={})


def test_the_state_counts_the_steps_as_the_board_does():
    """Before: « Étape 6 sur 7 » on s3 (the mini-steps counted), the board says « 3. »."""
    state = present(plan=PLAN, after="s3", shown=None, board=[], events=[], attempts=[])
    assert (state.etape, state.etapes, state.titre) == (3, 4, "La dérivée")
    assert state.restantes == ["À toi"]
    # on a mini-step: the step it follows
    state = present(plan=PLAN, after="q2", shown=None, board=[], events=[], attempts=[])
    assert (state.etape, state.etapes, state.titre) == (2, 4, "La pente en un point")


def test_back_to_step_2_is_the_second_step_of_the_board_never_a_mini_step():
    """Feedback 6 and 8: « étape 2 » went to `plan[1]`, the mini-step q1 (the answer asked
    before, played again); feedback 6, `revenir: 6`: a number counted with the mini-steps."""
    session = _session()
    state = present(plan=PLAN, after="s4", shown=None, board=[], events=[], attempts=[])
    back = step_asked("Retourne à l'étape 2", state.etape, state.etapes)
    assert back == 2
    assert _step_back(session, SimpleNamespace(ok=True, back_to=back)) == "s2"
    assert _step_back(session, SimpleNamespace(ok=True, back_to=1)) == "s1"
    assert _step_back(session, SimpleNamespace(ok=True, back_to=4)) == "s4"
    assert _step_back(session, SimpleNamespace(ok=True, back_to=6)) is None  # no step 6
    for n, sid in enumerate(["s1", "s2", "s3", "s4"], start=1):  # any N valid
        assert _step_back(session, SimpleNamespace(ok=True, back_to=n)) == sid


def test_a_jump_forward_counts_the_same_way():
    session = _session()
    got = _step_ahead(session, SimpleNamespace(ok=True, forward=3))
    assert got == ["La dérivée", "À toi"]


def test_after_a_new_programme_step_n_is_still_the_board_s():
    """After a change of programme: the old steps kept (s1, s2), then the new ones."""
    plan = [*PLAN[:5], ("s5", "La dérivée seconde"), ("s6", "Un exemple"), ("s7", "À toi")]
    session = _session(plan)
    state = present(plan=plan, after="s6", shown=None, board=[], events=[], attempts=[])
    assert (state.etape, state.etapes) == (4, 5)
    assert _step_back(session, SimpleNamespace(ok=True, back_to=2)) == "s2"
    assert _step_back(session, SimpleNamespace(ok=True, back_to=3)) == "s5"


def test_the_board_number_of_a_mini_step_is_the_step_it_follows():
    session = _session()
    kept = session.header.plan
    assert board_number(session, kept, "q2") == 2
    assert board_number(session, kept, "q1t") == 1
    session.numbering = {"s2": 5}
    assert board_number(session, kept, "q2") == 5


def test_another_notion_goes_on_with_the_numbering(client) -> None:  # noqa: F811
    """Point 5 (capture of 12/12: « 1. Une vitesse qui change » then « 1. La dérivée de la
    fonction double »): the new programme follows the steps already on the board."""
    from app.routes.generation import _fil

    sid = start(client)
    session, generator = _fil(sid)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    out = asyncio.run(generator.replan(session, "s2", ["Idée", "Exemple", "À toi"], "Autre"))
    assert out is not None and out.get("titre") == "Autre"
    new = [p["id"] for p in out["plan"]][-3:]
    assert [session.numbering[i] for i in new] == [3, 4, 5]
    lst = next(
        a["el"] for a in session.replan["beat"]["do"] if a.get("el", {}).get("type") == "list"
    )
    assert lst["start"] == 3


# --- point 6: the page « Ta question » of the capture of 12/12 ---------------------------------


def test_an_answer_zone_with_one_card_writes_it_beside_its_texts():
    """`fin-derivee-double.png`: two formulas on the left, the card « Calcul de la pente de la
    sécante AB » alone at the far right, the rest of the page empty. R25 sent an aside without
    a text beside it into `fil`; a real aside (beside a text) stayed in the narrow column far
    right. Now, nothing in `visuel`: it goes there, beside the texts."""
    from app.scenario.layout import ANNEX_X0, FIGURE_COL, MARGE_COL, TEXT_COL
    from tests.test_r25_recommence import _laid, _with_mini, text

    p, laid = _laid(
        _with_mini(
            [
                text("q1_f", "pente = $\\\\frac{9 - 4}{3 - 2}$"),
                text("q1_g", "$= \\\\frac{5}{1} = 5$"),
                text("q1_c", "Calcul de la pente de la sécante AB", zone="aparte"),
            ]
        )
    )
    assert laid["cahier"]["annexes"]
    assert p.boxes["q1_f"].x == ANNEX_X0 + TEXT_COL[0]
    card = p.boxes["q1_c"]
    assert card.x == ANNEX_X0 + FIGURE_COL[0]  # right beside the texts
    assert card.x < ANNEX_X0 + MARGE_COL[0]  # never alone at the far right
    assert card.y <= p.boxes["q1_g"].bottom  # level with them
