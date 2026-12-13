"""R2 (test of 10/12, point 30): « C'est bon j'ai compris, explique plutôt le boosting » rewrote
the title and the next step, then the lesson went back to the steps of the OLD plan. Cause: the
model only knows the first plan (it is in the conversation) and sends it back with the step
(« if the plan must change, return the whole plan »); the new plan reused the old ids, so the
old plan passed the checks and replaced the new one. Simulated models only: no paid call."""

import json

import pytest

from app.providers.simulated import SimulatedLLM
from tests.test_judge import client, start  # noqa: F401 - fixture

BOOSTING = "C'est bon j'ai compris, explique plutôt le boosting"


def _walk(client, sid: str, after: str) -> list[dict]:  # noqa: F811
    """The lesson played to its end from `after`: each step received, with its plan."""
    got = []
    for _ in range(12):
        out = client.post(f"/generation/fil/{sid}/suite", json={"after": after}).json()
        if out["type"] == "end":
            return got
        assert out["type"] == "step", json.dumps(out)[:300]
        got.append(out)
        after = out["step"]["id"]
    raise AssertionError("the lesson never ends")


@pytest.fixture
def old_plan_sent_back(monkeypatch):
    """The model sends back the first plan of the lesson with every next step (what a real
    model did: it only sees that plan in the conversation)."""
    first: dict = {}
    fil = SimulatedLLM._fil

    def sends_old_plan(self, first_msg: str, last: str, count: int, cahier: bool) -> str:
        text = fil(self, first_msg, last, count, cahier)
        if count == 1:
            first["plan"] = json.loads(text)["header"]["plan"]
        elif "écris l'étape" in last and first.get("plan"):
            return json.dumps({"plan": first["plan"]} | json.loads(text), ensure_ascii=False)
        return text

    monkeypatch.setattr(SimulatedLLM, "_fil", sends_old_plan)
    return first


def test_never_a_step_of_the_old_plan_after_another_notion(client, old_plan_sent_back) -> None:  # noqa: F811
    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})  # s2 prepared
    old = old_plan_sent_back["plan"]
    gone = {p["id"] for p in old[1:]}
    out = client.post(
        f"/generation/fil/{sid}/intervention", json={"after": "s1", "text": BOOSTING}
    ).json()
    assert out["plan"]["titre"] == "Le boosting"
    new = out["plan"]["plan"]
    assert new[0]["id"] == "s1" and not {p["id"] for p in new[1:]} & gone  # fresh ids
    wanted = [(p["id"], p["title"]) for p in new[1:]]
    steps = _walk(client, sid, "s1")
    # only the new plan, in its order, to its end; never a step of the old one
    assert [s["step"]["id"] for s in steps] == [pid for pid, _ in wanted]
    for s in steps:
        assert [(p["id"], p["title"]) for p in s["plan"][1:]] == wanted
    state = client.get(f"/generation/fil/{sid}").json()
    assert state["header"]["title"] == "Le boosting"
    assert [(p["id"], p["title"]) for p in state["header"]["plan"][1:]] == wanted
    # T4: the old « Au programme » wiped off (never left struck), the new one written instead
    beat = steps[0]["step"]["beats"][0]
    erase = next(a for a in beat["do"] if a["do"] == "erase")
    assert erase["ids"] == ["g_prog_t", "g_prog"]
    assert not any(a["do"] == "strike" for a in beat["do"])
    drawn = [a for a in beat["do"] if a["do"] == "draw"]
    assert [a["el"]["id"] for a in drawn] == ["g_prog2_n", "g_prog2"]  # R4: `_n`, another notion
    assert drawn[0]["el"]["text"] == "**Au programme**"
    assert out["plan"]["efface"] == ["g_prog_t", "g_prog"]


def test_the_model_is_told_the_new_plan_with_every_step(client) -> None:  # noqa: F811
    from app.generation.prompts import fil_next_message
    from app.routes.generation import _fil

    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    client.post(f"/generation/fil/{sid}/intervention", json={"after": "s1", "text": BOOSTING})
    session, _ = _fil(sid)
    nxt = session.plan_after("s1")
    message = fil_next_message(session, "s1", nxt.id)
    assert "Changement de plan demandé par l'élève" in message
    assert "« Le boosting »" in message and nxt.title in message
    assert "ne rends pas de `plan`" in message


def test_a_step_prepared_before_the_change_never_brings_the_old_plan_back(client) -> None:  # noqa: F811
    """A step written for the old plan (here: s2, prepared before the change and committed
    after it) keeps its text, but never puts its header (the old plan) back."""
    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})  # s2 prepared
    out = client.post(
        f"/generation/fil/{sid}/intervention", json={"after": "s2", "text": BOOSTING}
    ).json()
    assert out["plan"] is not None
    wanted = [p["title"] for p in out["plan"]["plan"]]
    steps = _walk(client, sid, "s2")
    assert steps and all([p["title"] for p in s["plan"]] == wanted for s in steps)


def test_the_camera_shows_the_old_programme_struck_far_above() -> None:
    """R2: the strike of the old « Au programme » was done out of sight (the camera stayed on
    the new list): the beat now looks at it first (`look`), then comes down to write."""
    from app.scenario.layout import Rect, shows
    from tests.test_cahier import lesson, text
    from tests.test_follow import cameras, filler

    prog = {
        "do": "draw",
        "el": {
            "type": "list",
            "id": "g_prog",
            "ordered": True,
            "aside": True,
            "items": ["Un", "Deux", "Trois"],
        },
    }
    change = [
        {"do": "strike", "ids": ["g_prog"], "items": [1, 2]},
        {
            "do": "draw",
            "el": {
                "type": "text",
                "id": "g_prog2_t",
                "text": "**Nouveau programme**",
                "aside": True,
            },
        },
        {
            "do": "draw",
            "el": {
                "type": "list",
                "id": "g_prog2",
                "ordered": True,
                "aside": True,
                "items": ["Quatre", "Cinq"],
            },
        },
        text("t_new"),
    ]
    raw = lesson([text("t0"), prog], filler(8), filler(8, "g"), change)
    out, cams = cameras(raw)
    cam = cams[3]
    old = Rect(*out["els"]["g_prog"]["box"])
    assert not shows(Rect(*cam["view"]), old)  # far above where the lesson is written
    assert "look" in cam and shows(Rect(*cam["look"]), old)  # but shown first


# --- R2, point 32: the result of a right answer written under the calculation -----------------


def test_result_line_reuses_the_solution_line_or_writes_the_value_and_unit() -> None:
    from app.generation.fil import result_line
    from app.scenario.models import Question

    def q(solution_text: str, value: float, unit: str | None = "A") -> Question:
        draw = {"do": "draw", "el": {"type": "text", "id": "t_sol", "text": solution_text}}
        return Question.model_validate(
            {
                "ask": "Calcule I.",
                "answer": {"type": "number", "value": value, "unit": unit},
                "hints": ["U = R I"],
                "solution": [{"say": "On divise.", "do": [draw]}],
            }
        )

    assert result_line(q("$I = \\frac{12}{6} = 2\\,A$", 2)) == "$I = \\frac{12}{6} = 2\\,A$"
    assert result_line(q("On divise 12 par 6.", 2)) == "**Résultat :** 2 A"
    assert result_line(q("Rien", 18000, "m")) == "**Résultat :** 18 000 m"
    assert result_line(q("Rien", 25.2, None)) == "**Résultat :** 25,2"


def test_a_right_number_is_written_before_the_next_step_without_a_call(client) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = start(client)
    session, generator = _fil(sid)
    after = "s1"
    for _ in range(8):  # up to the first question with a number answer
        out = client.post(f"/generation/fil/{sid}/suite", json={"after": after}).json()
        step = session.find_step(out["step"]["id"])
        if step.question is not None and step.question.answer.type == "number":
            break
        after = out["step"]["id"]
    else:
        pytest.skip("no number question in the simulated lesson")
    qid = out["step"]["id"]
    nxt = client.post(f"/generation/fil/{sid}/suite", json={"after": qid}).json()
    assert nxt["step"]["beats"][0]["say"] != "C'est bien ça : j'écris le résultat."
    calls = len(generator.records)
    value = step.question.answer.value
    event = {"step": qid, "kind": "reponse", "text": str(value), "correct": True}
    again = client.post(
        f"/generation/fil/{sid}/suite", json={"after": qid, "events": [event]}
    ).json()
    first = again["step"]["beats"][0]
    assert first["say"] == "Du premier coup ! J'écris le résultat."  # Q5 (point 5)
    assert first["do"][0]["el"]["id"] == f"res_{qid}"
    assert len(generator.records) == calls  # no call
    # once only, and the step committed is the one the browser got
    twice = client.post(
        f"/generation/fil/{sid}/suite", json={"after": qid, "events": [event]}
    ).json()
    assert [b["say"] for b in twice["step"]["beats"]] == [b["say"] for b in again["step"]["beats"]]
    client.post(f"/generation/fil/{sid}/suite", json={"after": again["step"]["id"]})
    assert session.find_step(again["step"]["id"]).beats[0].say == first["say"]


# --- R2, point 33: « bonne question » never said ------------------------------------------------


@pytest.mark.parametrize(
    ("said", "kept"),
    [
        (
            "C'est une très bonne question ! Le boosting corrige les erreurs.",
            "Le boosting corrige les erreurs.",
        ),
        ("Bonne question : on divise U par R.", "On divise U par R."),
        ("Ah, bonne question ! Alors regarde.", "Alors regarde."),
        ("Excellente question, vraiment. Regarde.", "Regarde."),
        ("Tu poses la question du signe.", "Tu poses la question du signe."),
    ],
)
def test_no_praise_of_the_question(said: str, kept: str) -> None:
    from app.generation.judge import no_praise

    assert no_praise(said) == kept


def test_a_judgement_and_a_mini_step_never_say_bonne_question(client) -> None:  # noqa: F811
    from app.generation import judge as judge_mod

    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    out = client.post(
        f"/generation/fil/{sid}/intervention",
        json={"after": "s1", "text": "Pourquoi on prend la dérivée ? Montre le calcul au tableau"},
    ).json()
    assert "bonne question" not in out["dit"].lower()
    assert judge_mod._spoken("C'est une très bonne question, bien vu.") == "Bien vu."
    mini = client.get(f"/generation/fil/{sid}/intervention/etape").json()
    assert "bonne question" not in json.dumps(mini, ensure_ascii=False).lower()


def test_the_mini_step_of_the_simulated_model_loses_its_praise() -> None:
    from app.generation.fil import _without_praise
    from app.providers.simulated import mini_step
    from app.scenario.models import Step

    step = Step.model_validate(mini_step("q1"))
    assert "bonne question" in json.dumps(mini_step("q1"), ensure_ascii=False).lower()
    cleaned = _without_praise(step)
    assert "bonne question" not in cleaned.model_dump_json().lower()
    assert cleaned.beats[0].say == "Reprenons ce point en une ligne."
