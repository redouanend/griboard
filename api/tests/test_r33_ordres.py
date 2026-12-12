"""R33 (trial of 12/12 17 h 45): an order to move described (« retourne là où tu parlais de la
pente ») is found by the decision in the plan (titles and the start of what each step said);
« Quelle étape ? » is a cached phrase of every tutor."""

from __future__ import annotations

import asyncio
import tomllib
from pathlib import Path

from app.generation.fil import FilGenerator, FilSession
from app.generation.judge import INTERVENE_SYSTEM, intervene_message
from app.providers.simulated import ScriptedLLM
from app.routes.generation import PLAN_SAID_CHARS, plan_lines
from app.voice.tutors import SITUATIONS


def _session() -> FilSession:
    from tests.test_fil import RAW
    from tests.test_generation import HAIKU, REQUEST, dumps, limited

    llm = ScriptedLLM(replies=[dumps({"header": RAW["header"], "steps": [RAW["steps"][0]]})])
    g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
    session = FilSession(REQUEST)

    async def run():
        return [e async for e in g.start(session)]

    asyncio.run(run())
    return session


def test_plan_lines_give_the_start_of_what_a_written_step_said():
    session = _session()
    lines = plan_lines(session)
    plan = session.header.plan
    assert len(lines) == len(plan)
    first = " ".join(b.say for b in session.steps[0].beats)
    assert lines[0].startswith(f"{plan[0].title} — « ")
    assert " ".join(first.split())[:30] in lines[0]
    assert len(lines[0]) <= len(plan[0].title) + PLAN_SAID_CHARS + 8
    # a step not written yet: its title only
    assert lines[-1] == plan[-1].title or len(session.steps) == len(plan)


def test_the_decision_sees_the_plan_numbered_and_the_rule_of_a_described_step():
    message = intervene_message(
        "retourne là où tu parlais de la pente",
        statement="f(x) = x²",
        plan=["Le problème — « On cherche la pente… »", "La tangente"],
        step_title="La tangente",
        sentence="On trace la tangente.",
    )
    assert (
        "Plan de la leçon :\n1. Le problème — « On cherche la pente… »\n2. La tangente\n" in message
    )
    assert "<eleve>\nretourne là où tu parlais de la pente\n</eleve>" in message
    assert "Revenir à une étape décrite" in INTERVENE_SYSTEM
    assert "Tu veux dire l'étape N (son titre) ?" in INTERVENE_SYSTEM


def test_quelle_etape_is_a_phrase_of_every_tutor():
    assert "quelle_etape" in SITUATIONS
    config = tomllib.loads(
        (Path(__file__).parents[1] / "config" / "tuteurs.toml").read_text(encoding="utf-8")
    )
    for tutor in config["tuteur"].values():
        phrases = tutor["relances"]["quelle_etape"]
        assert len(phrases) == 3 and all(p.endswith("?") for p in phrases)


def test_gribou_has_a_neutral_reaction_to_je_sais_pas():
    from tests.test_s12b import GRIBOU

    assert GRIBOU.phrase("sais_pas.0") == "Pas de souci."
    assert "sais_pas.5" in GRIBOU.keys()
    assert GRIBOU.public()["reactions"]["sais_pas"] == 6
    said = " ".join(GRIBOU.reactions["sais_pas"]).lower()
    assert "pas tout à fait" not in said and "presque" not in said
