"""R7: one short question per step in « Je participe » (DECISIONS 10/12 10 h 27, test of 10/12
point 54), the genres varied, judged by the code where it can, the cost measured. Everything
simulated (no paid API)."""

from __future__ import annotations

import pytest

from app.generation import fil as fil_module
from app.generation import prompts as prompts_module
from app.generation.fil import FilGenerator, FilSession
from app.generation.fil_compare import play_lesson
from app.generation.judge import by_code, expected_text
from app.generation.prompts import (
    FIL_MODES,
    LessonRequest,
    fil_next_message,
    fil_start_message,
)
from app.generation.questions import (
    FIL_QUESTIONS_PLAN,
    exempt,
    genre_of,
    last_genre,
    question_error,
    with_genre,
    with_questions,
    word_found,
)
from app.providers.simulated import ScriptedLLM, SimulatedLLM
from app.scenario import prompt
from app.scenario.models import PlanItem, Question, Step
from tests.test_generation import HAIKU, dumps, limited

STATEMENT = "Un réservoir conique se remplit."


def _plan(*titles: str) -> list[PlanItem]:
    return [PlanItem(id=f"s{k}", title=t, kind="explain", dur=40) for k, t in enumerate(titles, 1)]


def _q(genre: str | None = None, **more) -> dict:
    base = {
        "ask": "Combien font 3 fois 4 ?",
        "answer": {"type": "number", "value": 12},
        "hints": ["Compte de 4 en 4."],
        "solution": [{"say": "Trois fois quatre font douze."}],
    }
    if genre:
        base["genre"] = genre
    return base | more


def _step(sid: str, question: dict | None) -> Step:
    beats = [{"say": "On regarde le tableau ensemble avant de chercher la suite."}]
    if question is None:
        return Step.model_validate({"id": sid, "kind": "explain", "beats": beats})
    return Step.model_validate(
        {"id": sid, "kind": "question", "beats": beats, "question": question}
    )


QCM = {
    "ask": "Quelle méthode corrige les erreurs une à une ?",
    "answer": {"type": "choice", "index": 1},
    "choices": ["Le bagging", "Le boosting", "La forêt"],
}


# --- 1. the plan: a question on every step but the introduction and « À retenir » ------------


def test_the_plan_asks_on_every_step_but_the_introduction_and_the_summary() -> None:
    plan = _plan("Le sujet", "L'idée", "Un exemple", "Le piège", "À retenir")
    kinds = [p.kind for p in with_questions(plan, set())]
    assert kinds == ["explain", "question", "question", "question", "explain"]
    # a step titled « À retenir » before the end, a mini-step, a step already written: untouched
    plan = _plan("Le sujet", "À retenir sur l'idée", "Un exemple", "Conclusion")
    plan.insert(2, PlanItem(id="q1", title="Ta question", kind="explain", dur=20))
    kinds = {p.id: p.kind for p in with_questions(plan, {"s1"})}
    assert kinds == {"s1": "explain", "s2": "explain", "q1": "explain", "s3": "question",
                     "s4": "explain"}  # fmt: skip
    assert exempt(plan, "q1") and exempt(plan, "s1") and exempt(plan, "s4")


def test_the_mode_sets_the_kinds_and_jecoute_asks_nothing() -> None:
    from app.scenario.check import validate_header

    session = FilSession(LessonRequest(STATEMENT), "interactif")
    header = {
        "version": 1,
        "lang": "fr",
        "layout": "cahier",
        "title": "Réservoir",
        "mode": "notion",
        "plan": [p.model_dump() for p in _plan("A", "B", "C", "D", "À retenir")],
    }
    session.header = validate_header(header)
    session.kinds = {p.id: p.kind for p in session.header.plan}
    session.set_mode("interactif")
    # Q12 (was Q3): a notion asks at step 2 at the latest (a short plan: step 2 asks)
    assert [p.kind for p in session.header.plan] == ["explain", "question", "question",
                                                     "question", "explain"]  # fmt: skip
    session.set_mode("expose")  # « J'écoute »: no question at all
    assert {p.kind for p in session.header.plan} == {"explain"}
    session.set_mode("interactif")
    assert [p.kind for p in session.header.plan].count("question") == 3
    # an exercise asks from step 2
    session.header = session.header.model_copy(update={"mode": "exercise"})
    session.set_mode("interactif")
    assert [p.kind for p in session.header.plan].count("question") == 3


def test_q3_a_notion_asks_after_its_example_a_short_one_still_asks() -> None:
    plan = _plan("Le sujet", "Un exemple", "La règle", "Le piège", "À retenir")
    kinds = [p.kind for p in with_questions(plan, set(), example_first=True)]
    assert kinds == ["explain", "question", "question", "question", "explain"]  # Q12
    short = _plan("Le sujet", "Un exemple", "À retenir")  # too short to lose a question
    assert [p.kind for p in with_questions(short, set(), example_first=True)][1] == "question"


# --- 2. the step: its question, short, a genre other than the last one -----------------------


def test_the_genre_is_read_or_found_never_a_refused_step() -> None:
    assert Question.model_validate(_q("QCM")).genre == "qcm"
    assert Question.model_validate(_q("Prédire")).genre == "predire"
    assert Question.model_validate(_q("devinette")).genre is None  # dropped, never refused
    assert genre_of(Question.model_validate(_q())) == "calcul"
    assert genre_of(Question.model_validate(_q(**QCM))) == "qcm"
    two = QCM | {"choices": ["Monter", "Descendre"], "answer": {"type": "choice", "index": 0}}
    assert genre_of(Question.model_validate(_q(**two))) == "predire"
    word = {"answer": {"type": "text", "criteria": ["variance"]}}
    assert genre_of(Question.model_validate(_q(**word))) == "completer"
    assert with_genre(_step("s2", _q())).question.genre == "calcul"  # written by the code


def test_a_step_without_question_or_with_the_same_genre_is_repaired() -> None:
    plan = with_questions(_plan("Sujet", "A", "B", "C", "À retenir"), set())
    explained = _step("s2", None)
    assert question_error(plan, [], explained).startswith("question_missing")
    assert question_error(plan, [], _step("s1", None)) == ""  # the introduction
    assert question_error(plan, [], _step("s5", None)) == ""  # « À retenir »
    first = _step("s2", _q("qcm", **QCM))
    assert question_error(plan, [first], _step("s3", _q("calcul"))) == ""
    again = question_error(plan, [first], _step("s3", _q("qcm", **QCM)))
    assert again.startswith("question_rule") and "never two `qcm`" in again
    assert "`predire`" in again and "`qcm`," not in again
    assert last_genre([first, _step("s3", _q("calcul"))]) == "calcul"
    # Q4 (point 5): two `calcul` in a row are allowed
    calc = _step("s2", _q("calcul"))
    assert question_error(plan, [calc], _step("s3", _q("calcul"))) == ""


@pytest.mark.parametrize(
    ("question", "said"),
    [
        (_q("qcm", **(QCM | {"choices": ["Oui", "Non"]})), "exactly 3"),
        (_q("calcul", answer={"type": "text", "criteria": ["douze"]}), "`number` or an `expr`"),
        (_q("predire", answer={"type": "text", "criteria": ["ça monte"]}), "free-text"),
        (_q("calcul", ask="Calcule le volume. Puis donne la hauteur ?"), "one short sentence"),
        (_q("calcul", ask="Combien " + "de litres " * 25 + "?"), "one short sentence"),
        (_q("calcul", solution=[{"say": "Une phrase de solution qui explique."}] * 3), "2 beats"),
    ],
)
def test_a_long_or_open_question_is_refused(question: dict, said: str) -> None:
    plan = with_questions(_plan("Sujet", "A", "B", "À retenir"), set())
    error = question_error(plan, [], _step("s2", question))
    assert error.startswith("question_rule") and said in error


def test_a_decimal_number_is_not_a_second_sentence() -> None:
    plan = with_questions(_plan("Sujet", "A", "B", "À retenir"), set())
    ask = "Que vaut le débit pour h = 0.5 m, en m³/min ?"
    assert question_error(plan, [], _step("s2", _q("calcul", ask=ask))) == ""


# --- 3. the messages: outside the base prompt -------------------------------------------------


def test_the_rules_are_told_outside_the_base_prompt() -> None:
    req = LessonRequest(STATEMENT)
    assert FIL_QUESTIONS_PLAN in fil_start_message(req, "interactif")
    assert FIL_QUESTIONS_PLAN not in fil_start_message(req, "expose")
    assert "une question courte par étape" in FIL_MODES["interactif"]
    text = prompt.PROMPT_FILE.read_text(encoding="utf-8")
    assert "notions_cles" not in text  # R7: only the « Où en es-tu ? » of old lessons used it
    assert prompt.prompt_sizes(text)["tokens_without_examples"] < 11950


async def _lesson(monkeypatch=None, off: bool = False):
    if off:  # the lesson as before R7: the kinds of the model, no rule told
        monkeypatch.setattr(fil_module, "with_questions", lambda plan, done, *_, **__: plan)
        monkeypatch.setattr(fil_module, "question_error", lambda *a, **k: "")
        monkeypatch.setattr(prompts_module, "genre_note", lambda steps: "")
        monkeypatch.setattr(prompts_module, "FIL_QUESTIONS_PLAN", "")
    sim = limited(SimulatedLLM())
    gen = FilGenerator(HAIKU, llm_for=lambda _spec: sim)
    session = FilSession(LessonRequest(STATEMENT), "interactif")
    figures = await play_lesson(gen, session)
    return gen, session, figures


async def test_every_step_of_a_simulated_lesson_asks_and_varies_its_genre() -> None:
    gen, session, figures = await _lesson()
    assert figures.status == "valide"
    plan = [p for p in session.header.plan if not p.id.startswith("q")]
    steps = {s.id: s for s in session.steps}
    assert steps[plan[0].id].question is None and steps[plan[-1].id].question is None
    asked = [steps[p.id] for p in plan[1:-1]]
    assert asked and all(s.question is not None for s in asked)
    genres = [genre_of(s.question) for s in asked]
    # Q4: never two `qcm` or two `predire` in a row (two `calcul` allowed)
    pairs = zip(genres, genres[1:], strict=False)
    assert all(a != b or a not in ("qcm", "predire") for a, b in pairs), genres
    # the step message tells the genre to avoid
    nxt = fil_next_message(session, plan[1].id, plan[2].id)
    if genres[0] in ("qcm", "predire"):  # Q4: the only genres never repeated
        assert f"La question précédente était `{genres[0]}`" in nxt
    else:
        assert "La question précédente" not in nxt


async def test_cost_of_the_questions_measured_in_a_simulated_lesson(monkeypatch) -> None:
    """Point 3: calls and tokens added by the questions, in a simulated lesson (the simulated
    model writes what it is told; usage estimated from the characters, as everywhere)."""
    gen, session, figures = await _lesson()
    before_gen, before_session, before = await _lesson(monkeypatch, off=True)

    def tokens(g: FilGenerator) -> tuple[int, int, int]:
        # R45: the take-up of the scripted student's « Je ne sais pas » is not a question's
        # cost (one or two short calls, in both lessons)
        rec = [r for r in g.records if "remediation" not in r.attempt]
        return (
            sum(r.input_tokens + r.cache_write_tokens for r in rec),  # paid in full
            sum(r.cache_read_tokens for r in rec),  # read from the cache (a tenth)
            sum(r.output_tokens for r in rec),
        )

    def asked(s: FilSession) -> list[Question]:
        return [st.question for st in s.steps if st.question is not None]

    now, then = asked(session), asked(before_session)
    assert len(now) > len(then)

    # no generation call more: the questions are written with their steps (no repair here)
    def written(g: FilGenerator) -> int:
        return sum(1 for r in g.records if "remediation" not in r.attempt)

    assert written(gen) == written(before_gen) and figures.repairs == before.repairs == 0
    # judged by the code (the expected answer said): no call to the exchange model
    model_judged = [q for q in now if by_code(q, expected_text(q)) is None]
    assert model_judged == []
    tin, tcache, tout = tokens(gen)
    bin_, bcache, bout = tokens(before_gen)
    extra_in, extra_cache, extra_out = tin - bin_, tcache - bcache, tout - bout
    print(
        f"\nR7 cost: questions {len(then)} -> {len(now)}, calls {before.calls} -> {figures.calls},"
        f" input +{extra_in} tokens (+{extra_cache} from the cache), output +{extra_out}"
        f" tokens, judged by the model: 0"
    )
    assert 0 < extra_out < 300 * (len(now) - len(then) + 1)
    # Q4: the plan's notes per step. R45: measured on the calls that write a step (8); the
    # same tokens as before per call (+1 870), the step written again after « Je ne sais
    # pas » (late in the lesson without questions, early with them) no longer hides a part
    assert extra_in + extra_cache < 2000 * written(gen)


# --- 4. the code's judgement of a word to complete --------------------------------------------


def test_the_missing_word_is_judged_by_the_code() -> None:
    q = Question.model_validate(
        _q("completer", answer={"type": "text", "criteria": ["la variance"]})
    )
    assert word_found(q, "Variance") and word_found(q, "c'est la variance")
    assert by_code(q, "la variance").verdict == "juste"
    assert by_code(q, "l'écart type") is None  # another word: the model (a synonym?)
    other = Question.model_validate(_q("predire", answer={"type": "text", "criteria": ["monte"]}))
    assert by_code(other, "monte") is None  # only a « compléter »
    long = Question.model_validate(
        _q("completer", answer={"type": "text", "criteria": ["dit que l'erreur baisse vite"]})
    )
    assert not word_found(long, "dit que l'erreur baisse vite")


# --- 5. the repair in the lesson ----------------------------------------------------------------


def _beats(sid: str) -> list[dict]:
    # Q8: the sentence says what the beat writes (« idée de l'étape »); Q10: three different
    # openings (the same one more than twice in a lesson is refused)
    says = [
        f"Étape {sid} : on regarde l'idée de l'étape écrite au tableau.",
        f"Pour {sid}, cette idée prépare la suite pas à pas.",
        f"Garde {sid} en tête : la suite s'appuie dessus.",
    ]
    text = {"type": "text", "id": f"t_{sid}", "text": f"Idée de l'étape {sid}."}
    return [
        {"say": says[0], "do": [{"do": "draw", "el": text}]},
        {"say": says[1]},
        {"say": says[2]},
    ]


def _raw(sid: str, question: dict | None) -> dict:
    if question is None:
        return {"id": sid, "kind": "explain", "beats": _beats(sid)}
    return {"id": sid, "kind": "question", "beats": _beats(sid), "question": question}


async def test_a_step_with_the_genre_of_the_last_question_is_repaired_once() -> None:
    header = {
        "version": 1,
        "lang": "fr",
        "layout": "cahier",
        "title": "Réservoir",
        "mode": "exercise",  # Q3: a notion would ask nothing at step 2 (its example)
        "length": "court",
        # the model planned explanations only: the code sets the questions
        "plan": [p.model_dump() for p in _plan("Sujet", "A", "B", "C", "À retenir")],
    }
    header["plan"][3]["genre"] = "methode"  # Q4: declared at s4 (the code adds none before s2)
    replies = [
        dumps({"header": header, "steps": [_raw("s1", None)]}),
        dumps({"step": _raw("s2", _q("qcm", **QCM))}),
        dumps({"step": _raw("s3", _q("qcm", **QCM))}),  # the same genre: refused (Q4: qcm)
        dumps({"step": _raw("s3", _q("calcul"))}),
    ]
    llm = ScriptedLLM(replies=replies)
    g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
    session = FilSession(LessonRequest(STATEMENT), "interactif")
    _ = [e async for e in g.start(session)]
    assert [p.kind for p in session.header.plan][:4] == [
        "explain",
        "question",
        "question",
        "question",
    ]
    out = await g.next_step(session, "s1", [])
    assert out["step"]["question"]["genre"] == "qcm"
    asked = llm.requests[-1].messages[-1].content
    assert "`question`" in asked and "`question.genre`" in asked and "précédente" not in asked
    out = await g.next_step(session, "s2", [])
    assert out["step"]["question"]["genre"] == "calcul"
    s3 = [r for r in g.records if r.step == "s3"]
    assert [r.outcome for r in s3] == ["invalide", "valide"]
    assert s3[0].error_types == "question" and "never two `qcm`" in s3[0].error_messages[0]
    told = next(
        m.content for r in llm.requests for m in r.messages if "écris l'étape `s3`" in m.content
    )
    assert "La question précédente était `qcm`" in told
