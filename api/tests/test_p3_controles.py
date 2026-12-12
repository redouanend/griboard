"""P3 (trial of 11/12, 17 h 20): the answer written before its question, a monotony that the
figure contradicts, an instruction read aloud. Refused once (the faulty beat asked again),
then the faulty sentence cut by the code (never the question). No real call."""

import copy

import pytest

from app.generation import controls
from app.generation.controls import claim_of, cut, monotone, problems, said_rule
from app.generation.fil import FilGenerator, FilSession
from app.generation.prompts import (
    FIL_QUESTION_RULE,
    FIL_SHOW,
    FIL_SHOW_AGAIN,
    LessonRequest,
    fil_start_message,
    system_prompt,
)
from app.providers.simulated import ScriptedLLM
from tests.test_generation import HAIKU, REQUEST, SONNET, dumps, limited
from tests.test_r5_mise_en_page import RAW

# --- the trial of 11/12: « Comprendre la dérivée d'une fonction en un point » ----------------

ASK = "Quand x augmente, la courbe y = x² monte-t-elle…"
CHOICES = ["de plus en plus vite", "de moins en moins vite", "à vitesse constante"]


def _text(el_id: str, words: str) -> dict:
    return {"do": "draw", "el": {"type": "text", "id": el_id, "text": words}}


def _curve(fn: str = "x^2", domain=(-2, 2)) -> dict:
    return {
        "do": "draw",
        "el": {
            "type": "figure",
            "id": "fig",
            "w": 400,
            "h": 300,
            "items": [
                {
                    "type": "axes",
                    "id": "ax",
                    "x": 40,
                    "y": 20,
                    "w": 300,
                    "h": 240,
                    "xr": [-2, 2],
                    "yr": [0, 4],
                },
                {"type": "curve", "id": "cb", "on": "ax", "fn": fn, "domain": list(domain)},
            ],
        },
    }


def _step(*beats: tuple[str, list], question: dict | None = None) -> dict:
    step = {"id": "s2", "kind": "question" if question else "explain"}
    step["beats"] = [{"say": say, "do": do} for say, do in beats]
    if question:
        step["question"] = question
    return step


def _question(index: int = 0, choices: list[str] = CHOICES, ask: str = ASK) -> dict:
    return {
        "ask": ask,
        "answer": {"type": "choice", "index": index},
        "choices": choices,
        "hints": ["Regarde la courbe."],
        "solution": [{"say": "De plus en plus vite : la pente grandit."}],
        "genre": "qcm",
    }


def _types(step: dict) -> list[str]:
    return [p.type for p in problems(step)]


# --- 1. the answer written before its question -----------------------------------------------


def test_the_answer_written_before_its_question_is_refused():
    step = _step(
        ("On trace la courbe de x².", [_curve()]),
        (
            "Regarde comment elle monte.",
            [_text("t_v", "Quand x augmente, f(x) augmente de plus en plus vite.")],
        ),
        question=_question(),
    )
    found = [p for p in problems(step) if p.type == "given"]
    assert len(found) == 1
    assert found[0].beat == "beats[1]" and found[0].ids == ("t_v",)
    assert "answer_given" in found[0].msg and "de plus en plus vite" in found[0].msg


def test_the_answer_said_before_its_question_is_refused_too():
    step = _step(
        ("Quand x augmente, la courbe monte de plus en plus vite.", []),
        ("À toi de jouer.", []),
        question=_question(),
    )
    assert [p.beat for p in problems(step)] == ["beats[0]"]


@pytest.mark.parametrize(
    "words",
    [
        "Quand x augmente, la courbe monte-t-elle de plus en plus vite ?",  # a question
        "La courbe monte : de plus en plus vite ou de moins en moins vite ?",  # alternatives
        "Elle monte : vite ou lentement, à toi de voir.",  # not every key word
        "La pente est de plus en plus grande.",  # not the idea of the question
    ],
)
def test_what_does_not_give_the_answer(words):
    step = _step((words, []), ("À toi de jouer.", []), question=_question())
    assert _types(step) == []


def test_a_number_answer_is_not_compared_by_words():
    q = {
        "ask": "Que vaut f(3) ?",
        "answer": {"type": "number", "value": 9},
        "hints": ["Calcule."],
        "solution": [{"say": "f(3) = 9."}],
    }
    assert _types(_step(("On sait que f(3) = 9.", []), question=q)) == []


def test_a_word_to_complete_written_before():
    q = {
        "ask": "Le coefficient directeur de la tangente s'appelle le nombre …",
        "answer": {"type": "text", "criteria": ["dérivé"]},
        "hints": ["Un mot du titre."],
        "solution": [{"say": "Le nombre dérivé."}],
        "genre": "completer",
    }
    given = _step(("Le coefficient directeur de la tangente s'appelle le nombre dérivé.", []))
    given["question"] = q
    assert _types(given) == ["given"]


# --- 2. a monotony that the figure contradicts -----------------------------------------------


def test_the_claim_of_the_trial_is_false_on_the_domain_drawn():
    step = _step(("Quand x augmente, f(x) augmente.", [_curve()]))
    found = problems(step)
    assert [p.type for p in found] == ["claim"]
    assert "false_claim" in found[0].msg and "[−2 ; 2]" in found[0].msg


@pytest.mark.parametrize(
    "words",
    [
        "Pour x positif, f(x) augmente.",
        "Sur [0 ; 2], la courbe monte.",
        "Pour $x \\geq 0$, f est croissante.",
        "À droite de 0, la fonction augmente.",
        "Quand x augmente, la pente augmente.",  # the slope, not the function
        "f diminue puis augmente.",  # both directions
        "Ici, f augmente.",  # a restriction the code cannot read: skipped
        "f n'augmente pas partout.",
    ],
)
def test_true_or_unread_claims_pass(words):
    assert _types(_step((words, [_curve()]))) == []


def test_a_decreasing_claim_and_a_written_claim():
    assert _types(_step(("Pour x négatif, f diminue.", [_curve()]))) == []
    assert _types(_step(("f diminue.", [_curve()]))) == ["claim"]
    step = _step(("On trace.", [_curve(), _text("t_c", "La fonction est croissante.")]))
    assert [p.ids for p in problems(step)] == [("t_c",)]


def test_claims_read():
    assert claim_of("Quand x augmente, f(x) augmente de plus en plus vite.") == (
        "up",
        float("-inf"),
        float("inf"),
    )
    assert claim_of("Pour x > 1, y diminue.") == ("down", 1.0, float("inf"))
    assert claim_of("Entre −1 et 3, la courbe monte.") == ("up", -1.0, 3.0)
    assert claim_of("La pente augmente.") is None


def test_monotony_by_sympy_or_by_samples():
    assert monotone("x^2", "x", -2, 2, "up") is False
    assert monotone("x^2", "x", 0, 2, "up") is True
    assert monotone("exp(-x)", "x", -1, 3, "down") is True  # sampled
    assert monotone("sin(x)", "x", 0, 6, "up") is False
    assert monotone("a*x", "x", 0, 1, "up") is None  # a constant of the lesson: not decided
    assert monotone("x^2", "x", float("-inf"), 2, "up") is None


def test_no_claim_checked_without_one_curve_or_with_a_moving_domain():
    assert _types(_step(("f(x) augmente.", []))) == []
    two = _curve()
    two["el"]["items"].append(
        {"type": "curve", "id": "cd", "on": "ax", "fn": "2*x", "domain": [-2, 2]}
    )
    assert _types(_step(("f(x) augmente.", [two]))) == []
    assert _types(_step(("f(x) augmente.", [_curve(domain=(-2, "t"))]))) == []


def test_the_function_is_never_run_by_python(monkeypatch):
    import builtins

    def no(*_a, **_k):
        raise AssertionError("eval/exec called")

    monkeypatch.setattr(builtins, "eval", no)
    monkeypatch.setattr(builtins, "exec", no)
    assert monotone("exp(-x)*sin(3*x)", "x", 0, 5, "up") is False
    assert monotone("__import__('os')", "x", 0, 1, "up") is None


# --- 3. an instruction read aloud ------------------------------------------------------------


@pytest.mark.parametrize(
    ("words", "refused"),
    [
        ("Je ne trace aucune droite : on regarde seulement la courbe.", True),
        ("Je n'écris pas la formule ici.", True),
        ("Je ne vais pas dessiner le repère.", True),
        ("On ne trace aucune tangente pour l'instant.", True),
        ("Aucune droite n'est tracée : regarde la courbe.", True),
        ("Aucune droite verticale ne coupe la courbe deux fois.", False),
        ("Je te l'explique simplement, sans dessin.", False),  # the code's own sentence
        ("Je trace la tangente en a.", False),
        ("Sans calculer, devine le signe.", False),
    ],
)
def test_an_instruction_read_aloud(words, refused):
    assert said_rule(words) is refused
    found = _types(_step((words, [])))
    assert found == (["said"] if refused else [])


def test_only_what_is_said_is_checked_for_instructions():
    step = _step(("Regarde.", [_text("t_n", "Je ne trace aucune droite.")]))
    assert _types(step) == []


def test_the_first_beat_already_played_is_not_checked():
    step = _step(("Je ne trace aucune droite.", []), ("Regarde.", []))
    assert _types(step) == ["said"]
    assert problems(step, skip_first=True) == []


# --- the last resort: the faulty sentence cut -------------------------------------------------


def test_the_sentence_cut_never_the_question():
    step = _step(
        ("On trace la courbe de x².", [_curve()]),
        (
            "Regarde comment elle monte. Je ne trace aucune droite.",
            [_text("t_v", "Quand x augmente, f(x) augmente de plus en plus vite.")],
        ),
        question=_question(),
    )
    found = problems(step)
    assert {p.type for p in found} == {"given", "said", "claim"}
    out, lines, whole = cut(step, found)
    assert out["beats"][1]["say"] == "Regarde comment elle monte."
    assert whole == {"t_v"}  # its only sentence: the element goes whole
    assert out["question"] == step["question"]
    assert "Je ne trace aucune droite." in lines


def test_a_beat_with_only_the_faulty_sentence_gives_its_actions_to_the_one_before():
    step = _step(
        ("On commence.", [_text("a", "Une ligne.")]),
        ("Je ne trace aucune droite.", [_text("b", "Une autre ligne.")]),
    )
    out, lines, _ = cut(step, problems(step))
    assert len(out["beats"]) == 1
    assert [a["el"]["id"] for a in out["beats"][0]["do"]] == ["a", "b"]
    assert lines == ["Je ne trace aucune droite."]


def test_a_text_of_several_sentences_keeps_the_others():
    step = _step(
        ("On trace.", [_curve(), _text("t", "Voici la parabole. La fonction est croissante.")])
    )
    out, _, whole = cut(step, problems(step))
    assert whole == set()
    assert out["beats"][0]["do"][1]["el"]["text"] == "Voici la parabole."


# --- in the lesson: asked again once, then cut ----------------------------------------------

SAID = "Je ne trace aucune droite : on regarde seulement la courbe."


def _with_instruction() -> dict:
    step = copy.deepcopy(RAW["steps"][1])
    step["beats"][2]["say"] += " " + SAID
    return step


async def _lesson(*replies: dict):
    header, steps = RAW["header"], RAW["steps"]
    main = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [steps[0]]})]
        + [dumps({"step": r}) for r in replies]
    )
    backup = ScriptedLLM(replies=[dumps({"step": steps[1]})] * 2)
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    session = FilSession(REQUEST, mode="expose")
    _ = [e async for e in g.start(session)]
    out = await g.next_step(session, "s1", [])
    return g, session, out, main, backup


async def test_the_instruction_asked_again_then_cut():
    wrong = _with_instruction()
    g, session, out, main, backup = await _lesson(wrong, wrong)
    s2 = [r for r in g.records if r.step == "s2"]
    assert [r.outcome for r in s2] == ["invalide", "valide"]
    assert s2[0].error_types == "said"
    assert s2[-1].dropped == [f"sentence cut (said): {SAID!r}"]
    said = " ".join(b["say"] for b in out["step"]["beats"])
    assert "Je ne trace" not in said and "Regarde bien" in said
    assert not backup.requests
    # the targeted repair asked the faulty beat only
    repair = main.requests[2].messages[-1].content
    assert "said_instruction" in repair and "beats[2]" in repair


async def test_the_instruction_corrected_by_the_model():
    g, _, out, _, _ = await _lesson(_with_instruction(), RAW["steps"][1])
    s2 = [r for r in g.records if r.step == "s2"]
    assert [r.outcome for r in s2] == ["invalide", "valide"]
    assert s2[-1].dropped == []


async def test_a_step_without_fault_passes_at_once():
    g, _, _, _, _ = await _lesson(RAW["steps"][1])
    assert [r.outcome for r in g.records if r.step == "s2"] == ["valide"]


def test_every_recorded_scenario_passes_the_controls():
    """No false alarm on the scenarios of the repository (examples, recette, fixtures)."""
    import json
    import pathlib

    root = pathlib.Path(__file__).resolve().parents[2]
    files = [
        *root.glob("docs/recette/scenarios/*.json"),
        *pathlib.Path(controls.__file__).parents[1].glob("scenario/exemples/*.json"),
    ]
    seen = 0
    for path in files:
        data = json.loads(path.read_text(encoding="utf-8"))
        for step in data.get("steps", []) if isinstance(data, dict) else []:
            seen += 1
            assert problems(step) == [], (path.name, step.get("id"))
    assert seen > 50


# --- the rules told au fil -------------------------------------------------------------------


def test_the_rules_are_told_au_fil_not_in_the_base_prompt():
    # Q3: « jamais la réponse avant la question », the code checks it
    assert "Jamais la réponse avant la question" in FIL_QUESTION_RULE
    # Q3: FIL_RIGOR merged into FIL_SHOW (told with the start), one line with each step
    assert "pour x positif" in FIL_SHOW and "je ne trace aucune droite" in FIL_SHOW
    assert FIL_SHOW in fil_start_message(LessonRequest("La dérivée."), "interactif")
    assert FIL_SHOW not in system_prompt()
    assert len(FIL_SHOW_AGAIN) < 300


def test_f1_beats_already_sent_are_never_checked() -> None:
    """F1 + P3: with the stream, several beats are already played; none of them is checked."""
    step = {
        "id": "s2",
        "kind": "explain",
        "beats": [
            {"say": "On regarde la courbe."},
            {"say": "Je ne trace aucune droite : on regarde seulement la courbe."},
            {"say": "Voilà."},
        ],
    }
    from app.generation import controls as c

    assert any(p.type == "said" for p in c.problems(step))
    assert not [p for p in c.problems(step, 2) if p.type == "said"]
