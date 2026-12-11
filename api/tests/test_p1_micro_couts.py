"""P1: strict decisions (a field outside the contract logged and counted, a known field of the
wrong type asked again once), the costs followed on /admin (tokens per role, escalations, voice
cache, cost of a minute of lesson), the voice served by the cache logged. Simulated models and
voices only: no paid call."""

import asyncio
import json
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.accounts.models import LessonUsage, now
from app.generation.journal import LlmCall, MemoryJournal, unknown_count
from app.generation.judge import decide, judge, read_decided_full, read_judged_full
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from app.routes import admin as admin_route
from app.routes.generation import _log_exchange
from app.voice.journal import TtsCall
from tests.contract import decided
from tests.test_b0b_temps import env, google, me, run  # noqa: F401 (the fixture)
from tests.test_b0h import (
    client,  # noqa: F401 (the fixture)
    paying,  # noqa: F401 (the fixture)
)
from tests.test_judge import TEXT
from tests.test_s11c_voix import CountingTTS, voice

SPEC = get_registry().get("haiku")
ARGS = {
    "statement": "Le théorème de Pythagore",
    "plan": ["Le triangle rectangle"],
    "step_title": "Le triangle rectangle",
    "sentence": "Dans un triangle rectangle…",
}
GOOD = json.loads(decided(forme="orale", dit="Oui, il faut un angle droit."))


def _text(**more) -> str:
    return json.dumps(GOOD | more, ensure_ascii=False)


# --- 3. strict decisions ---------------------------------------------------------------------


def test_an_unknown_field_is_noted_and_the_decision_kept() -> None:
    out, why, notes = read_decided_full(_text(humeur="joyeux", pedagogie="socratique"))
    assert out is not None and why == "" and out.dit.startswith("Oui")
    assert notes == ["champ: inconnu humeur", "champ: pedagogie inconnu socratique"]


def test_an_unknown_intent_is_noted_when_a_known_one_remains() -> None:
    out, _, notes = read_decided_full(_text(intentions=["question_cours", "blague"]))
    assert out is not None and out.intentions == ["question_cours"]
    assert notes == ["champ: intention inconnue blague"]


@pytest.mark.parametrize(
    ("field", "value", "said"),
    [
        ("dit", 42, "dit: texte attendu"),
        ("montrer", "e1", "montrer: liste attendue"),
        ("plan", [{"titre": "x"}], "plan: liste de textes attendue"),
        ("tableau", "efface", "tableau: liste attendue"),
    ],
)
def test_a_known_field_of_the_wrong_type_makes_the_decision_invalid(field, value, said) -> None:
    out, why, _ = read_decided_full(_text(**{field: value}))
    assert out is None and why.startswith("format: ") and said in why


def test_null_is_the_field_left_out() -> None:
    out, why, notes = read_decided_full(_text(verifie=None, montrer=None))
    assert out is not None and why == "" and notes == [] and out.montrer == []


def test_an_odd_item_of_the_actions_is_noted() -> None:
    out, _, notes = read_decided_full(_text(tableau=["efface", {"nom": "pause"}]))
    assert out is not None and notes == ["champ: tableau: 1 élément(s) non objet"]


def test_a_mistyped_decision_is_asked_again_once_and_its_notes_kept() -> None:
    llm = ScriptedLLM(replies=[_text(dit=["Oui."], humeur="x"), _text(ton="doux")])
    found = asyncio.run(decide("il faut un angle droit ?", spec=SPEC, llm=llm, **ARGS))
    assert len(llm.requests) == 2 and found.ok and found.notes == ["champ: inconnu ton"]
    assert found.failed is not None and found.failed.cause.startswith("format: dit")
    assert found.failed.notes == ["champ: inconnu humeur"]


def test_a_judgement_with_an_unknown_field_is_played_and_noted() -> None:
    reply = json.dumps({"verdict": "faux", "relance": "Regarde le débit.", "score": 3})
    out = asyncio.run(judge(TEXT, "x", statement="", spec=SPEC, llm=ScriptedLLM(replies=[reply])))
    assert out.verdict == "faux" and out.notes == ["champ: inconnu score"]


def test_a_mistyped_judgement_is_asked_again_once() -> None:
    bad = json.dumps({"verdict": "faux", "relance": ["Regarde."]})
    good = json.dumps({"verdict": "presque", "relance": "Presque."})
    llm = ScriptedLLM(replies=[bad, good])
    out = asyncio.run(judge(TEXT, "x", statement="", spec=SPEC, llm=llm))
    assert len(llm.requests) == 2 and out.verdict == "presque"
    _, why, _ = read_judged_full(bad)
    assert why.startswith("format: relance")
    # unreadable: not asked again (as before: the solution is shown)
    llm = ScriptedLLM(replies=["pas du JSON", good])
    assert asyncio.run(judge(TEXT, "x", statement="", spec=SPEC, llm=llm)).verdict is None
    assert len(llm.requests) == 1


def test_the_notes_are_logged_and_counted_in_cout() -> None:
    found = asyncio.run(
        decide(
            "x ?",
            spec=SPEC,
            llm=ScriptedLLM(replies=[_text(humeur="x", couleur="bleu")]),
            **ARGS,
        )
    )
    generator = SimpleNamespace(records=[], journal=MemoryJournal())
    session = SimpleNamespace(id="L1")
    asyncio.run(_log_exchange(session, generator, SPEC, "s1", "intervention", found))
    record = generator.journal.records[0]
    assert record.outcome == "valide"
    assert record.error_messages == ["champ: inconnu humeur", "champ: inconnu couleur"]
    assert unknown_count(generator.records) == 2


# --- 2. voice served by the cache ------------------------------------------------------------


def test_a_sentence_of_the_cache_is_logged_once_per_lesson(tmp_path: Path) -> None:
    inner = CountingTTS()
    first, _ = voice(tmp_path, inner)
    asyncio.run(first.say("Bonjour à tous."))
    asyncio.run(first.say("Bonjour à tous."))  # the same lesson: nothing more logged
    assert [r.outcome for r in first.journal.records] == ["ok"]
    second, _ = voice(tmp_path, inner)  # another lesson, same cache
    asyncio.run(second.say("Bonjour à tous."))
    asyncio.run(second.say("Bonjour à tous."))
    assert len(inner.calls) == 1
    assert [(r.outcome, r.cost_usd) for r in second.journal.records] == [("cache", 0.0)]


# --- 2. costs followed on /admin -------------------------------------------------------------


def _calls(c, rows: list[dict]) -> None:
    async def go(db):
        for r in rows:
            at = now() - timedelta(days=r.pop("days", 0))
            if r.pop("voice", False):
                db.add(
                    TtsCall(
                        series="lecon",
                        voice="v",
                        provider="fake",
                        model="m",
                        voice_id="v",
                        phrase="s1",
                        created_at=at,
                        **r,
                    )
                )
            else:
                db.add(LlmCall(model="m", model_id="m", attempt="a", created_at=at, **r))

    run(c, go)


def test_admin_follows_tokens_escalations_cache_and_minute(client) -> None:  # noqa: F811
    google(client)
    student = me(client)

    async def lessons(db):
        db.add(LessonUsage(id="L1", student_id=student.id, started_at=now(), minutes=10.0))
        db.add(
            LessonUsage(
                id="L2",
                student_id=student.id,
                started_at=now() - timedelta(days=3),
                minutes=5.0,
            )
        )
        db.add(
            LessonUsage(
                id="L3", student_id=student.id, started_at=now() - timedelta(days=20), minutes=9
            )
        )

    run(client, lessons)
    step = {"outcome": "valide", "input_tokens": 100, "output_tokens": 50}
    _calls(
        client,
        [
            {"lesson": "L1", "role": "scenario", "step": "s1", "cost_usd": 0.1, **step},
            {"lesson": "L1", "role": "scenario", "step": "s2", "cost_usd": 0.1, **step},
            {"lesson": "L1", "role": "escalade", "step": "s2", "cost_usd": 0.3, **step},
            {"lesson": "L1", "role": "echanges", "step": "s1", "cost_usd": 0.01, **step}
            | {"error_messages": ["champ: inconnu humeur"]},
            {"lesson": "L2", "role": "scenario", "step": "s1", "cost_usd": 0.2, "days": 3, **step},
            {"lesson": "L3", "role": "scenario", "step": "s1", "cost_usd": 1.0, "days": 20}
            | {"outcome": "valide"},
            {"lesson": "L1", "voice": True, "outcome": "ok", "cost_usd": 0.09},
            {"lesson": "L1", "voice": True, "outcome": "cache"},
            {"lesson": "L1", "voice": True, "outcome": "cache"},
            {"lesson": "L2", "voice": True, "outcome": "ok", "days": 3},
        ],
    )
    body = client.get("/admin/tableau").json()["suivi"]
    day, week = body["jour"], body["semaine"]
    assert body["seuil_escalade"] == admin_route.escalation_alert() == 0.12
    assert day["jetons_par_role"]["scenario"]["total"] == 300
    assert day["jetons_par_role"]["escalade"]["cout_usd"] == pytest.approx(0.3)
    assert week["jetons_par_role"]["scenario"]["total"] == 450  # L3 is older than 7 days
    assert (day["etapes"], day["etapes_escaladees"], day["part_escalade"]) == (2, 1, 0.5)
    assert day["alerte_escalade"] is True
    assert (week["etapes"], week["part_escalade"]) == (3, pytest.approx(0.3333, abs=1e-4))
    assert (day["phrases_voix"], day["phrases_cache"]) == (3, 2)
    assert day["part_cache_voix"] == pytest.approx(0.6667, abs=1e-4)
    assert week["part_cache_voix"] == 0.5
    assert day["minutes_lecon"] == 10.0
    assert day["cout_minute_usd"] == pytest.approx(0.6 / 10, abs=1e-4)
    assert week["cout_minute_usd"] == pytest.approx(0.8 / 15, abs=1e-4)
    assert day["hors_contrat"] == 1


def test_no_alert_at_or_below_the_threshold(client) -> None:  # noqa: F811
    google(client)
    rows = [
        {"lesson": "L9", "role": "scenario", "step": f"s{i}", "outcome": "valide"}
        for i in range(25)
    ]
    rows.append({"lesson": "L9", "role": "escalade", "step": "s0", "outcome": "valide"})
    _calls(client, rows)
    day = client.get("/admin/tableau").json()["suivi"]["jour"]
    assert day["part_escalade"] == 0.04 and day["alerte_escalade"] is False
    assert day["cout_minute_usd"] is None and day["part_cache_voix"] is None
