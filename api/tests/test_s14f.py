"""S14f: a new word of a step (optional field `word`), asked by the prompt « au fil »."""

import pytest
from pydantic import ValidationError

from app.generation.prompts import (
    FIL_WORD,
    LessonRequest,
    fil_next_message,
    fil_start_message,
    is_mini,
)
from app.scenario.models import NewWord, Step


def _step(**more):
    return {"id": "s1", "kind": "explain", "beats": [{"say": "On pose le calcul."}], **more}


def test_word_is_optional_and_checked():
    assert Step.model_validate(_step()).word is None
    step = Step.model_validate(
        _step(word={"term": "Chute libre", "definition": "mouvement sous la seule action du poids"})
    )
    assert step.word == NewWord(
        term="Chute libre", definition="mouvement sous la seule action du poids"
    )
    with pytest.raises(ValidationError):
        Step.model_validate(_step(word={"term": "Chute libre"}))
    with pytest.raises(ValidationError):
        Step.model_validate(_step(word={"term": "x", "definition": "d" * 141}))


def test_prompt_asks_for_the_word_in_the_steps_of_the_plan_only():
    assert '"word": {"term": "…", "definition": "…"}' in FIL_WORD
    assert "facultatif" in FIL_WORD and "Un seul par étape" in FIL_WORD
    assert is_mini("q1") and not is_mini("s2")
    from tests.test_s11f import _session

    for mode in ("interactif", "expose"):
        assert FIL_WORD in fil_start_message(LessonRequest("Un énoncé."), mode)
    session = _session()
    assert FIL_WORD in fil_next_message(session, "s2", "s3")
    assert FIL_WORD in fil_next_message(session, "s3", "s4")
