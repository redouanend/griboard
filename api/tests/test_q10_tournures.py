"""Q10 (re-reading of the Haiku cone after M2, 14/12): varied turns, credible typical errors.

- an opening said more than twice in the lesson is refused, with the list of the openings
  already taken (the beats played excepted); the Haiku bench of 14/12 is refused where it
  repeats, the hand-made examples never;
- the step prompt tells the openings already said; the start tells the rules (varied turns,
  credible errors with examples by domain, several ways to bring an error);
- the sentences of the code (validation, right answer) rotate, never the same twice in a row;
- the cached phrases `transition` and `prepare_reponse` have several variants per tutor.
No real call: scripted models only.
"""

from __future__ import annotations

import asyncio
import copy
import json
from pathlib import Path

from app.generation import banc_contenu as bc
from app.generation import fil, tournures
from app.generation.fil import FilGenerator, FilSession
from app.generation.prompts import (
    FIL_SHOW,
    LessonRequest,
    fil_next_message,
    fil_start_message,
)
from app.scenario.prompt import EXAMPLES_DIR
from app.voice.tutors import get_tutors
from tests.test_generation import HAIKU, ScriptedLLM, dumps, limited

ROOT = Path(__file__).parents[2]
RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))
HAIKU_M2 = ROOT / "docs" / "recette" / "contenu" / "archives" / "visuel-2026-12-14" / "haiku-m2"
SCENARIOS = ROOT / "docs" / "recette" / "scenarios"
HAND_MADE = [*EXAMPLES_DIR.glob("*.json"), *SCENARIOS.glob("*.json")]


def _steps(path: Path) -> list[dict]:
    return json.loads(path.read_text(encoding="utf-8")).get("steps") or []


def _refusals(steps: list[dict]) -> list[tuple[str, str]]:
    return [(p.step, p.beat) for i, s in enumerate(steps) for p in tournures.problems(steps[:i], s)]


def test_openings_are_normalised() -> None:
    assert tournures.opening("On pourrait penser que r reste égal à 3.")[0] == "on pourrait penser"
    assert tournures.opening("ON POURRAIT PENSER à dériver h.")[0] == "on pourrait penser"
    assert tournures.opening("Maintenant qu’on a le volume, voyons.")[0] == "maintenant qu'on a"
    assert tournures.opening("Élève : écris $V$ en fonction de h.")[0] == "eleve ecris x"
    assert tournures.opening("C'est bien ça.") is None  # too short to be a mold


def test_a_third_opening_is_refused_with_the_list_of_openings_taken() -> None:
    cone = _steps(HAIKU_M2 / "visuel-cone.scenario.json")
    found = tournures.problems(cone[:4], cone[4])
    assert [p.beat for p in found] == ["beats[3]", "solution[0]"]
    msg = found[0].msg
    assert "« maintenant qu'on a »" in msg and "already said 2 times" in msg
    assert "Openings already taken: « on pourrait penser » ×4; « maintenant qu'on a » ×3" in msg
    assert found[1].msg.count("« on pourrait penser »") >= 2
    # a beat already played (F1) is never asked again: only the solution left
    assert [p.beat for p in tournures.problems(cone[:4], cone[4], played=4)] == ["solution[0]"]
    # within one step, too
    step = {
        "id": "s9",
        "beats": [{"say": f"On pourrait penser que la réponse est {n}."} for n in range(3)],
    }
    assert [p.beat for p in tournures.problems([], step)] == ["beats[2]"]


def test_the_haiku_bench_is_refused_where_it_repeats_and_hand_made_examples_never() -> None:
    for name in ("cone", "rag", "voiture", "ressort", "derivee"):
        assert _refusals(_steps(HAIKU_M2 / f"visuel-{name}.scenario.json")), name
    assert len(HAND_MADE) >= 20
    for path in HAND_MADE:
        assert _refusals(_steps(path)) == [], path.name


def test_the_step_prompt_tells_the_openings_already_said() -> None:
    cone = _steps(HAIKU_M2 / "visuel-cone.scenario.json")
    note = tournures.note(cone[:4])
    # Q11: the exhausted openings named first, by name
    assert note.startswith("Ouvertures **épuisées**")
    assert "« maintenant qu'on a », « on pourrait penser »." in note
    assert "Ouvertures de phrase déjà employées" in note and "×3" not in note
    assert tournures.note([]) == ""
    session = _session_after_s2()
    message = fil_next_message(session, "s2", "s3")
    assert "Ouvertures de phrase déjà employées" in message


def test_the_start_tells_varied_turns_and_credible_errors() -> None:
    req = LessonRequest("Un réservoir conique se remplit à 1 m³/min.", "exercise")
    start = fil_start_message(req, "interactif")
    assert tournures.FIL_TOURNURES in start
    rules = tournures.FIL_TOURNURES
    for domain in ("maths", "physique", "chimie", "SVT", "informatique", "supérieur"):
        assert f"{domain} :" in rules, domain
    assert "jamais un calcul inventé" in rules and "« dh/dt = 1/h² »" in rules
    assert "pas toujours « On pourrait penser… Mais… »" in rules
    assert "Maintenant qu'on a les bases" not in FIL_SHOW  # the example that made the mold


def test_the_code_sentences_rotate_never_twice_in_a_row() -> None:
    for group in tournures.GROUPS:
        assert len(group) >= 3 and len(set(group)) == len(group)
        said: list[str] = []
        for _ in range(3 * len(group)):
            say = tournures.pick(group, said)
            assert not said or say != said[-1]
            said += [say, "Une phrase du modèle entre les deux."]
        firsts = said[::2][: len(group)]
        assert len(set(firsts)) == len(group)  # every variant before any comes back
        assert all(bc._by_code(s.format(said="12 m")) for s in group)
    assert tournures.pick(tournures.FIRST, []) == fil.FIRST_SAY  # the first: as before Q10
    assert not bc._by_code("On pourrait penser que r reste égal à 3.")


def test_the_correction_rotates_with_what_was_said() -> None:
    from types import SimpleNamespace

    question = SimpleNamespace(
        ask="Combien vaut x ?",
        answer=SimpleNamespace(type="number", value=-5, unit="", tol=None),
        choices=None,
        solution=[],
    )
    first = fil.correction_beat(question, "s3", explain=False)
    assert first["say"].startswith("La bonne réponse, c'était ") and "5" in first["say"]
    second = fil.correction_beat(question, "s5", explain=False, earlier=[first["say"]])
    assert second["say"] != first["say"] and "5" in second["say"]


def test_cached_waiting_phrases_have_variants() -> None:
    for tutor in get_tutors().tutors.values():
        for key in ("transition", "prepare_reponse"):
            variants = tutor.relances.get(key, ())
            assert len(set(variants)) >= 3, (tutor.id, key)


def _repeating(step: dict) -> dict:
    out = copy.deepcopy(step)
    for i, beat in enumerate(out["beats"][1:], start=1):
        beat["say"] = (
            f"On pourrait penser que l'eau monte toujours pareil, temps {i}. " + beat["say"]
        )
    return out


def _session_after_s2() -> FilSession:
    session = FilSession(LessonRequest(RESERVOIR["header"]["title"], "exercise"), "expose")
    from app.scenario.models import Header, Step

    session.header = Header.model_validate(RESERVOIR["header"])
    session.steps = [Step.model_validate(s) for s in RESERVOIR["steps"][:2]]
    return session


def test_refused_once_then_repaired_in_a_lesson_au_fil() -> None:
    header, s1, s2, s3 = RESERVOIR["header"], *RESERVOIR["steps"][:3]
    llm = ScriptedLLM(
        replies=[
            dumps({"header": header, "steps": [s1]}),
            dumps({"step": _repeating(s2)}),
            dumps({"step": s2}),
            dumps({"step": s3}),
        ]
    )

    async def go():
        g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
        session = FilSession(LessonRequest(header["title"], "exercise"), "expose")
        _ = [e async for e in g.start(session)]
        await g.drain()
        out = await g.next_step(session, "s1", [])
        return g, out

    g, out = asyncio.run(go())
    assert out["step"]["id"] == "s2"
    # the beats already played (F1) stay; the third one, held back, is written again
    says = [b["say"] for b in out["step"]["beats"]]
    assert sum("On pourrait penser" in s for s in says) == 2 and "On pourrait" not in says[3]
    refused = [r for r in g.records if r.step == "s2" and r.outcome != "valide"]
    assert len(refused) == 1 and any("tournure" in m for m in refused[0].error_messages)
    asked = llm.requests[2].messages[-1].content  # the repair asked
    assert "« on pourrait penser »" in asked and "Openings already taken" in asked
