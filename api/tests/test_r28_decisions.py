"""R28 (essai du 12/12 à 0 h 45, DECISIONS 12/12 1 h 15): what the tutor decides after an
intervention. One test (or more) per point of the session prompt; no real call (scripted)."""

from __future__ import annotations

import asyncio
import io
import json

import pytest
from pydantic import ValidationError

from app.generation import banc_interventions as banc
from app.generation import demandes, sais_pas, traces
from app.generation.judge import contradiction, decide, judge, read_decided
from app.generation.presented import PresentationState
from app.generation.questions import ASK_MAX, shorter_ask
from app.providers.simulated import ScriptedLLM
from app.scenario.mend import mend
from app.scenario.models import Question, Step
from tests.contract import decided
from tests.test_judge import SPEC, STATEMENT, client, start  # noqa: F401 - fixture

run = asyncio.run

QUESTION = Question.model_validate(
    {
        "ask": "Que vaut le taux d'accroissement de x² entre 1 et 3 ?",
        "answer": {"type": "number", "value": 4},
        "hints": ["Calcule f(3) − f(1), puis divise par 3 − 1."],
        "solution": [{"say": "f(3) − f(1) = 9 − 1 = 8, divisé par 2 : le taux vaut 4."}],
    }
)


def _judged(relance: str, verdict: str = "faux") -> str:
    return json.dumps({"verdict": verdict, "ce_qui_manque": "", "relance": relance})


def _judge(text: str, replies: list[str], before: int = 0, given: list[str] | None = None):
    llm = ScriptedLLM(replies=list(replies))
    found = run(
        judge(
            QUESTION,
            text,
            statement=STATEMENT,
            spec=SPEC,
            llm=llm,
            unknown_before=before,
            hints_given=given or [],
        )
    )
    return found, llm


# --- 1. « Je sais pas » ------------------------------------------------------------------------


def test_dont_know_is_read_alone_never_in_a_question() -> None:
    for said in ("Je sais pas.", "euh je sais pas du tout", "aucune idée !", "j'en sais rien",
                 "Je ne vois pas", "chais pas"):  # fmt: skip
        assert sais_pas.dont_know(said), said
    for said in ("je sais pas ce que veut dire limite", "c'est 4", "je sais pas, comme tu veux"):
        assert not sais_pas.dont_know(said), said


def test_dont_know_first_time_a_new_hint_never_off_topic() -> None:
    # the model says « hors sujet », then the same advice as the hint shown: both refused
    found, llm = _judge(
        "je sais pas",
        [
            _judged("Ce n'est pas la question, revenons à la question.", "hors_sujet"),
            _judged("Calcule f(3) moins f(1), puis divise par 3 moins 1."),
        ],
    )
    assert len(llm.requests) == 2
    assert "jamais `hors_sujet`" in llm.requests[0].messages[-1].content
    # neither new: the first hint of the question never said is taken (no third call)
    assert found.verdict == "faux" and not found.fin and found.relance == QUESTION.hints[0]
    # that one said already too: the answer explained
    hint = _judged(QUESTION.hints[0])
    found, _ = _judge("je sais pas", [hint, hint], given=QUESTION.hints)
    assert found.fin and found.relance == sais_pas.EXPLAINED
    found, llm = _judge(
        "je sais pas",
        [_judged("Pense à la formule du taux : l'écart des images sur l'écart des x.")],
    )
    assert found.verdict == "faux" and not found.fin and "formule du taux" in found.relance
    assert len(llm.requests) == 1


def test_dont_know_never_the_same_advice_twice() -> None:
    given = ["Pense à la formule du taux : l'écart des images sur l'écart des x."]
    found, llm = _judge(
        "aucune idée",
        [
            _judged("Pense à la formule du taux : écart des images sur écart des x."),
            _judged("Commence par le carré de 3 : combien vaut-il ?"),
        ],
        given=given,
    )
    assert len(llm.requests) == 2 and "Indices déjà donnés" in llm.requests[1].messages[-1].content
    assert found.relance.startswith("Commence par le carré de 3") and not found.fin


def test_dont_know_second_time_the_answer_explained_without_a_call() -> None:
    found, llm = _judge("je sais toujours pas", [], before=1)
    assert found.verdict == "faux" and found.fin and llm.requests == []
    assert found.public()["fin"] is True


def test_dont_know_counted_by_the_route(client) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = start(client)
    for after in ("s1", "s2"):
        client.post(f"/generation/fil/{sid}/suite", json={"after": after})
    session, _ = _fil(sid)
    step = next(s for s in session.steps if s.question is not None)
    first = client.post(
        f"/generation/fil/{sid}/reponse", json={"step": step.id, "text": "je sais pas"}
    ).json()
    assert first["verdict"] == "faux" and not first.get("fin")
    again = client.post(
        f"/generation/fil/{sid}/reponse", json={"step": step.id, "text": "je sais pas"}
    ).json()
    assert again["verdict"] == "faux" and again["fin"] is True
    assert sais_pas.count_before(session.answers, step.id) == 2


def test_dont_know_in_an_intervention_is_the_answer() -> None:
    state = PresentationState(etape=2, etapes=4, question=QUESTION.ask)
    off = read_decided(decided(intentions=["hors_sujet"], forme="recentrer", dit="Revenons-y."))
    assert "jamais hors sujet" in contradiction(off, state, "je sais pas")
    said = read_decided(
        decided(
            intentions=["reponse_eleve"],
            reprise="attendre",
            dit="Ce n'est pas la question. Calcule f(3) d'abord ?",
        )
    )
    assert "ce n'est pas la question" in contradiction(said, state, "je sais pas")
    hint = read_decided(
        decided(intentions=["reponse_eleve"], reprise="attendre", dit="Calcule f(3) d'abord ?")
    )
    assert contradiction(hint, state, "je sais pas") == ""


# --- 2. an intervention is never left without an answer ---------------------------------------


@pytest.mark.parametrize(
    "heard",
    [
        "j'ai pas compris pourquoi h tend vers 0",
        "pourquoi on divise par h ?",
        "attends c'est quoi f'",
    ],
)
def test_silence_refused_for_a_real_sentence(heard: str) -> None:
    out = read_decided(decided(intentions=["incomprehension"], reponse="taire", dit=""))
    assert contradiction(out, None, heard).startswith("taire pour une vraie phrase")


@pytest.mark.parametrize("heard", ["ok", "euh…", "d'accord merci", "hmm"])
def test_silence_kept_for_a_noise_or_an_acknowledgement(heard: str) -> None:
    out = read_decided(decided(intentions=["acquiescement"], reponse="taire", dit=""))
    assert contradiction(out, None, heard) == ""
    wait = read_decided(
        decided(
            intentions=["demande_action"],
            reponse="taire",
            dit="",
            reprise="hold",
            actions=["pause"],
        )
    )
    assert contradiction(wait, None, "attends, je note") == ""  # the pause is the answer


def test_silence_then_an_answer_at_the_second_attempt() -> None:
    llm = ScriptedLLM(
        replies=[
            decided(intentions=["incomprehension"], reponse="taire", dit=""),
            decided(
                intentions=["incomprehension"],
                dit="Le taux, c'est l'écart des images divisé par h.",
                reprise="auto",
                cible="Pourquoi on divise par h ?",
            ),
        ]
    )
    found = run(
        decide(
            "j'ai pas compris pourquoi on divise par h",
            statement=STATEMENT,
            plan=banc.PLAN,
            step_title=banc.PLAN[1],
            sentence=banc.SAID[-1],
            spec=SPEC,
            llm=llm,
            state=banc.base_state(),
        )
    )
    assert found.ok and found.said() and "taire" in found.failed.cause


# --- 3. a request with two meanings: asked back with 2 quick answers --------------------------


def test_two_meanings_asked_with_two_quick_answers() -> None:
    both = read_decided(
        decided(
            reponse="preciser",
            reprise="attendre",
            dit="Tu veux la dérivée seconde, ou la dérivée de la fonction double ?",
            reponses_rapides=["La dérivée seconde", "La fonction double"],
        )
    )
    assert demandes.quick_ask_error(both) == ""
    alone = both.model_copy(update={"reponses_rapides": []})
    assert demandes.quick_ask_error(alone).startswith("question de précision sans ses 2")
    guessed = both.model_copy(update={"reprise": "replanifier", "plan": ["La fonction double"]})
    assert "nouveau plan" in contradiction(guessed)


def test_the_bench_asks_back_the_double_derivative() -> None:
    results = run(banc.run(only="r28-", out=io.StringIO()))
    assert results and all(not bad for _, bad, _ in results), [
        (c.name, bad) for c, bad, _ in results if bad
    ]


# --- 4. a programme made again: 3 steps at least, numbered after the others -------------------


def test_programme_made_again_has_three_steps() -> None:
    assert demandes.full_plan(["La dérivée seconde"], new_notion=True) == [
        "La dérivée seconde",
        demandes.EXAMPLE_TITLE,
        demandes.YOURS_TITLE,
    ]
    assert len(demandes.full_plan(["L'idée", "Un exemple"], new_notion=True)) == 3
    assert demandes.full_plan(["La suite"], new_notion=False) == ["La suite"]
    llm = ScriptedLLM(
        replies=[
            decided(
                intentions=["demande_action"],
                reprise="replanifier",
                dit="D'accord, on passe à la dérivée seconde.",
                plan=["La dérivée seconde"],
                titre="La dérivée seconde",
            )
        ]
    )
    found = run(
        decide(
            "explique plutôt la dérivée seconde",
            statement=STATEMENT,
            plan=banc.PLAN,
            step_title=banc.PLAN[1],
            sentence="",
            spec=SPEC,
            llm=llm,
            state=banc.base_state(),
        )
    )
    assert found.ok and len(found.plan) == 3 and found.plan[1] == demandes.EXAMPLE_TITLE


# --- 5. an example asked: worked, with numbers ---------------------------------------------


def _step(*texts: str) -> Step:
    beats = [
        {
            "say": f"Temps {k}.",
            "do": [{"do": "draw", "el": {"type": "text", "id": f"t{k}", "text": t}}],
        }
        for k, t in enumerate(texts)
    ]
    return Step.model_validate({"id": "q1", "kind": "explain", "beats": beats})


def test_an_example_writes_a_calculation() -> None:
    assert demandes.example_asked("Montre un exemple") and demandes.example_asked("un exemple ?")
    assert not demandes.example_asked("pourquoi h tend vers 0 ?")
    light = _step("Par exemple, une voiture qui accélère.", "Sa vitesse change.")
    assert demandes.example_error(light).startswith("step `q1` is a worked example")
    full = _step("Données : f(x) = x², a = 1", "Taux : ((1+h)² − 1)/h = 2 + h", "Résultat : 2")
    assert demandes.example_error(full) == ""
    oral = read_decided(decided(dit="Prends x² en 1, le taux vaut 2 plus h."))
    assert demandes.example_form_error(oral, "montre un exemple").startswith("exemple demandé")
    board = read_decided(decided(forme="tableau", dit="Je te l'écris.", ecrire="x² en 1 : 2 + h"))
    assert demandes.example_form_error(board, "montre un exemple") == ""


def test_the_mini_step_of_an_example_is_checked(client) -> None:  # noqa: F811
    from app.generation.fil import _with_example, board_error

    check = _with_example(board_error)
    light = _step("Par exemple, une voiture.", "Elle accélère.")
    assert "worked example" in check(light)
    assert check(_step("f(x) = x², a = 1", "((1+h)² − 1)/h = 2 + h", "→ 2")) == ""


# --- 6. before the board closes: « Tu as besoin d'autre chose ? » -----------------------------


def test_the_end_question() -> None:
    for said in ("", "non", "Non merci.", "c'est bon, merci !"):
        assert demandes.end_answer(said) == "fin", said
    assert demandes.end_answer("oui, explique la dérivée seconde") == "autre"
    state = PresentationState(etape=4, etapes=4, question=demandes.END_QUESTION)
    llm = ScriptedLLM(replies=[])
    found = run(
        decide(
            "non merci",
            statement=STATEMENT,
            plan=banc.PLAN,
            step_title=banc.PLAN[-1],
            sentence="",
            spec=SPEC,
            llm=llm,
            state=state,
        )
    )
    assert found.ok and found.end and found.said() == "" and llm.requests == []
    from app.voice import tutors

    loaded = tutors.load()
    for tutor in loaded.tutors.values():
        phrases = tutor.relances["autre_chose"]
        assert len(phrases) >= 3 and all(
            p.casefold().endswith(demandes.END_QUESTION.casefold()) for p in phrases
        )


# --- 7. small slips repaired by the code ---------------------------------------------------


def test_an_empty_unit_of_a_step_answer_is_left_out() -> None:
    raw = {
        "ask": "Que vaut f(2) ?",
        "answer": {"type": "number", "value": 4, "unit": ""},
        "hints": ["Remplace x par 2."],
        "solution": [{"say": "f(2) = 4."}],
    }
    with pytest.raises(ValidationError) as err:
        Question.model_validate(raw)
    fixes = mend(raw, err.value.errors(include_url=False), "s3")
    assert fixes and "empty unit left out" in fixes[0][2]
    assert Question.model_validate(raw).answer.unit is None


def test_a_question_too_long_is_cut_to_its_question() -> None:
    long_ask = (
        "On a vu que la vitesse moyenne entre 1 et 3 secondes se calcule avec le taux, et que "
        "f(1) = 1 et f(3) = 9 sont écrits au tableau, juste au-dessus de la courbe tracée. "
        "Que vaut le taux d'accroissement entre 1 et 3 ?"
    )
    assert len(long_ask) > ASK_MAX
    step = Step.model_validate(
        {
            "id": "s3",
            "kind": "question",
            "beats": [
                {"say": "On a f(1) = 1 et f(3) = 9, entre 1 et 3."},
                {"say": "À toi."},
            ],
            "question": {
                "ask": long_ask,
                "answer": {"type": "number", "value": 4},
                "hints": ["Écart des images sur écart des x."],
                "solution": [{"say": "8 divisé par 2 : 4."}],
            },
        }
    )
    cut, fix = shorter_ask(step)
    assert cut.question.ask == "Que vaut le taux d'accroissement entre 1 et 3 ?" and fix
    # a number left out that the step never says: the model rewrites it (unchanged here)
    lost = step.model_copy(
        update={"question": step.question.model_copy(update={"ask": long_ask.replace("9", "7")})}
    )
    assert shorter_ask(lost) == (lost, "")


# --- 8. the times of each intervention ------------------------------------------------------


def test_each_intervention_has_its_times(client) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = start(client)
    session, _ = _fil(sid)
    session.interventions.append({"step": "s1", "tour": 3, "latency_s": 1.2, "debut_s": 0.8})
    session.interventions.append({"step": "s1", "tour": 5, "latency_s": 2.0})
    times = {"texte_final": 400, "decision": 2100, "premiere_phrase": 1500}
    # the turn of the browser is not the API's: joined to the last intervention without times
    res = client.post(
        f"/generation/fil/{sid}/intervention/trace",
        json={"tour": 4, "transcription": "pourquoi ?", "temps": times},
    )
    assert res.status_code == 204
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    last = cost["interventions"][-1]["ms"]
    assert last == {
        "fin_parole": 0,
        "texte_final": 400,
        "decision": 2100,
        "premier_mot": 1500,
        "api_decision_ms": 2000,
    }
    first = cost["interventions"][-2]["ms"]
    assert first["manque"] == ["texte_final", "decision", "premier_mot"]
    assert first["api_premier_mot_ms"] == 800
    assert session.traces[-1]["ms"]["texte_final"] == 400
    assert traces.unjoined(session.interventions, None) is None  # an answer, not traced here


def test_r32_dont_know_is_marked_for_the_browser() -> None:
    """R32 (trial of 12/12): the browser never says « Pas tout à fait » for « je sais pas »."""
    found, _ = _judge("je sais pas la réponse", [_judged("Pense à la formule du taux.")])
    assert found.sais_pas and found.public()["sais_pas"] is True
    assert sais_pas.dont_know("Je sais pas, Gribou.")
    found, _ = _judge("c'est 4", [_judged("Regarde encore.")])
    assert not found.sais_pas and "sais_pas" not in found.public()
