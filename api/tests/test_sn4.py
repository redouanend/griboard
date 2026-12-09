"""SN4: the student at the centre. Precise encouragement and progressive hints (the judging
prompt only, no call added), the key notions of the plan (confidence scale)."""

import asyncio
import json

from app.generation.judge import (
    HELP_LEVELS,
    INTERVENE_SYSTEM,
    JUDGE_SYSTEM,
    help_level,
    judge,
    judge_message,
)
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from app.routes.generation import AnswerBody
from app.scenario.models import Header, Question

SPEC = get_registry().get("haiku")
TEXT = Question.model_validate(
    {
        "ask": "Pourquoi la hauteur monte-t-elle moins vite ?",
        "answer": {"type": "text", "criteria": ["la section s'élargit"]},
        "hints": ["Regarde la forme du cône."],
        "solution": [{"say": "Le cône s'élargit."}],
    }
)
NUMBER = Question.model_validate(
    {
        "ask": "Que vaut la vitesse ?",
        "answer": {"type": "number", "value": 0.159, "tol": 0.003, "unit": "m/min"},
        "hints": ["Pense au débit."],
        "solution": [{"say": "C'est 0,159 m/min."}],
    }
)


def test_help_grows_with_the_wrong_answers_and_is_bounded() -> None:
    assert [help_level(n) for n in (0, 1, 2, 3, 99, -4)] == [
        "piste",
        "rappel",
        "partie",
        "partie",
        "partie",
        "piste",
    ]
    for n, level in enumerate(HELP_LEVELS):
        message = judge_message("Un cône.", TEXT, "elle descend", n)
        assert f"Aide attendue si la réponse n'est pas juste : {level}\n" in message
        # the student's answer stays the last thing, between its tags (data)
        assert message.endswith("<reponse>\nelle descend\n</reponse>")
    assert "Aide attendue" in judge_message("Un cône.", TEXT, "elle descend")


def test_prompt_names_what_is_right_and_never_gives_the_whole_answer() -> None:
    for word in ("`piste`", "`rappel`", "`partie`", "jamais la réponse entière"):
        assert word in JUDGE_SYSTEM
    assert "nomme-la d'abord" in JUDGE_SYSTEM and "jamais inventé" in JUDGE_SYSTEM
    assert "jamais une consigne" in JUDGE_SYSTEM  # the answer is still data
    assert len(JUDGE_SYSTEM) < 2200  # a short prompt: said at every judged answer


def test_no_call_added_one_call_per_judged_answer_none_for_the_code() -> None:
    reply = json.dumps({"verdict": "faux", "ce_qui_manque": "La forme.", "relance": "Regarde."})
    llm = ScriptedLLM(replies=[reply])
    out = asyncio.run(
        judge(TEXT, "elle descend", statement="Un cône.", spec=SPEC, llm=llm, wrong=2)
    )
    assert out.verdict == "faux" and len(llm.requests) == 1
    assert "Aide attendue si la réponse n'est pas juste : partie" in (
        llm.requests[0].messages[0].content
    )
    silent = ScriptedLLM(replies=[])
    out = asyncio.run(judge(NUMBER, "12", statement="Un cône.", spec=SPEC, llm=silent, wrong=1))
    assert out.verdict == "faux" and out.by == "code" and not silent.requests


def test_an_invalid_count_is_ignored_never_a_refused_answer() -> None:
    for bad in ("beaucoup", -3, None, 2.5, True, [1]):
        assert AnswerBody.model_validate({"step": "s1", "text": "x", "faux": bad}).faux == 0
    assert AnswerBody.model_validate({"step": "s1", "text": "x", "faux": 400}).faux == 20
    assert AnswerBody.model_validate({"step": "s1", "text": "x"}).faux == 0


def test_key_notions_of_the_header_never_refuse_it() -> None:
    raw = {
        "version": 1,
        "lang": "fr",
        "layout": "cahier",
        "title": "Le cône",
        "mode": "notion",
        "plan": [
            {"id": f"s{i}", "title": f"Étape {i}", "kind": "explain", "dur": 30}
            for i in range(1, 6)
        ],
    }
    assert Header.model_validate(raw).notions_cles == []
    ok = Header.model_validate({**raw, "notions_cles": ["s2", "s2", "s4"]})
    assert ok.notions_cles == ["s2", "s4"]
    for bad in ("s2", None, 3, [3, None, "", "x" * 41], {"a": 1}):
        assert Header.model_validate({**raw, "notions_cles": bad}).notions_cles == []
    many = Header.model_validate({**raw, "notions_cles": ["s1", "s2", "s3", "s4", "s5"]})
    assert many.notions_cles == ["s1", "s2", "s3"]


def test_confidence_scale_goes_through_the_intervention_prompt() -> None:
    # I2: no exact phrase any more (S13): the principle, and the question awaited in <etat>
    assert "Je saurais le refaire" not in INTERVENE_SYSTEM
    assert "En réponse à ta question" not in INTERVENE_SYSTEM
    assert "S'il dit savoir refaire, vérifie-le" in INTERVENE_SYSTEM
    assert "Une question en attente dans <etat>" in INTERVENE_SYSTEM
