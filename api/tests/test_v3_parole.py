"""V3 § 0: the real bench of 12/12 at 17 h 39 (`--mode parole --cas r2`, 7/9): the speech asked
a question then added a sentence; the agreement only saw the last one and the lesson went on.
Now the speech stops on its question (the sentences after it are not said, the repair noted)
and the lesson waits for the answer. No real call: the real answers are replayed."""

from __future__ import annotations

import asyncio
import io
import json
from pathlib import Path

from app.generation import banc_interventions as banc
from app.generation import parole
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from tests.test_v2_parole import ctx_of
from tests.test_v2b_parole import turn

run = asyncio.run
HAIKU = get_registry().get("haiku")
FIXTURE = Path(__file__).parent / "fixtures" / "v3_banc_reel.json"


def spoken(ctx, text):
    async def go():
        items = [item async for item in parole.speak(ctx, HAIKU, ScriptedLLM(replies=[text]))]
        return [v for k, v in items if k == "phrase"], items[-1][1]

    return run(go())


def test_the_nine_real_answers_of_17h39_hold_in_replay() -> None:
    cases = json.loads(FIXTURE.read_text(encoding="utf-8"))["cas"]
    replay = {name: {**reply, "_scale": 0.05} for name, reply in cases.items()}
    out = io.StringIO()
    results = run(banc.run_parole(replay=replay, out=out))
    assert len(results) == 9, out.getvalue()
    assert all(not bad for _, bad, _ in results), out.getvalue()
    by = {case.name: outcome for case, _, outcome in results}
    double = by["r29-derivee-double-reel"]
    assert double.said == [
        "Tu veux dire la dérivée seconde, ou la dérivée d'une fonction en un point ?"
    ]
    assert double.decision.resume == "attendre" and len(double.decision.quick) == 2
    assert any(parole.AFTER_QUESTION in r for r in double.repairs)
    hint = by["r29-sais-pas-indice-auto"]
    # R34 (point 1): its leading reassurance taken out, the hint said at once
    assert hint.said[-1] == "Combien vaut le taux ?" and len(hint.said) == 3
    assert hint.said[0].startswith("Pense à la formule")
    assert hint.decision.resume == "attendre" and hint.decision.forme == "orale"


def test_the_speech_stops_on_its_question() -> None:
    said, out = spoken(
        ctx_of("pourquoi on divise par h"), "C'est une pente. Tu vois ? Bon, on y va."
    )
    assert said == ["C'est une pente.", "Tu vois ?"]
    assert out.cut and out.dropped == [("Bon, on y va.", parole.AFTER_QUESTION)]


def test_a_question_closes_the_speech_even_after_three_sentences() -> None:
    text = "Un. Deux. Trois. Et quatre ? Cinq."
    said, out = spoken(ctx_of("explique"), text)
    assert said == ["Un.", "Deux.", "Trois.", "Et quatre ?"]
    # a fourth sentence that is not a question is still cut
    said, _ = spoken(ctx_of("explique"), "Un. Deux. Trois. Quatre. Cinq ?")
    assert said == ["Un.", "Deux.", "Trois."]


def test_a_choice_followed_by_a_sentence_waits_with_its_two_quick_answers() -> None:
    ask = "Tu veux dire la dérivée seconde, ou la dérivée d'une fonction en un point ?"
    items, out = turn(
        ctx_of("explique-moi la dérivée double"), ask + " Là, on est sur", 0.0, "{}", 0.0
    )
    assert [v for k, v in items if k == "phrase"] == [ask]
    assert out.decision.resume == "attendre" and len(out.decision.quick) == 2
    assert [k for k, _ in items][-1] == "fin"


def test_the_prompt_says_the_question_is_the_last_sentence() -> None:
    assert "toujours ta dernière phrase" in parole.PAROLE_SYSTEM


# --- the browser told which path to take (V3 § 1) ------------------------------------------------

from tests.test_judge import client  # noqa: E402,F401 - fixture
from tests.test_v2_parole import speech_mode  # noqa: E402,F401 - fixture


def _hello(client) -> dict:  # noqa: F811
    body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif"}
    with client.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
    events = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
    return events[0]


def test_the_session_tells_the_decision_path_by_default(client) -> None:  # noqa: F811
    assert _hello(client)["intervention"] == "decision"


def test_the_session_tells_the_speech_path(client, speech_mode) -> None:  # noqa: F811
    assert _hello(client)["intervention"] == "parole"
