"""Q8 (DECISIONS 14/12 3 h 45): what is written follows what is said, the number of a section.

- a text or a formula written and not said by its sentence is refused (a precise message:
  which beat, what is written, how to say it), once; then signalled only;
- the same meaning in other words passes (« le rayon vaut la moitié de la hauteur »);
- a result said is shown on the board in the same beat or the next one;
- the hand-made examples and the scenarios of the recette are never refused;
- a section title carries the number of its step in the programme of the board.
No real call: scripted models only.
"""

from __future__ import annotations

import asyncio
import copy
import json
from pathlib import Path

from app.generation import ecrit_oral as eo
from app.generation import montrer
from app.generation.fil import FilGenerator, FilSession
from app.generation.prompts import FIL_ECRIT_ORAL, LessonRequest, fil_start_message
from app.scenario import recette
from app.scenario.models import Step
from app.scenario.prompt import EXAMPLES_DIR
from tests.test_generation import HAIKU, ScriptedLLM, dumps, limited

RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))
ARCHIVES = Path(__file__).parents[2] / "docs" / "recette" / "contenu" / "archives"
CONE = ARCHIVES / "visuel-2026-12-14" / "haiku-m2" / "visuel-cone.scenario.json"


def _math(tex: str, eid: str = "f") -> dict:
    return {"do": "draw", "el": {"type": "math", "id": eid, "tex": tex}}


def _text(text: str, eid: str = "t") -> dict:
    return {"do": "draw", "el": {"type": "text", "id": eid, "text": text}}


def _step(*beats: tuple[str, list[dict]], sid: str = "s3") -> dict:
    return {"id": sid, "kind": "explain", "beats": [{"say": s, "do": d} for s, d in beats]}


# --- 1. what is written is said ---


def test_a_formula_written_and_not_said_is_refused_with_a_precise_message() -> None:
    step = _step(
        ("Le volume d'un cône, tu le connais.", []),
        ("Regarde bien la figure.", [_math(r"V = \frac{1}{3}\pi r^2 h", "f_vol")]),
    )
    found = eo.problems(step)
    assert [p.beat for p in found] == ["beats[1]"] and found[0].step == "s3"
    msg = found[0].msg
    assert msg.startswith("ecrit_oral: beats[1]") and "`f_vol`" in msg
    assert r"V = \frac{1}{3}\pi r^2 h" in msg  # what is written
    assert "« V égale 1 sur 3 pi r au carré h »" in msg  # what to say
    assert "ecrit_oral" in eo.warning(step) and "[1]" in eo.warning(step)
    assert eo.problems(step, played=2) == []  # a beat already played is never asked
    # a text off its sentence too
    off = _step(("On garde le volume en tête.", [_text("Le débit porte sur la masse.")]))
    assert eo.problems(off) and "Le débit porte sur la masse." in eo.problems(off)[0].msg


def test_the_same_meaning_in_other_words_passes() -> None:
    half = _math(r"r = \frac{h}{2}")
    for say in (
        "Donc r égale h sur deux.",
        "Le rayon vaut la moitié de la hauteur, à tout instant.",
        "Je l'écris.",
    ):
        assert eo.problems(_step((say, [half]))) == [], say
    cases = [
        (
            "Le niveau monte d'environ trente-deux centimètres par minute.",
            r"\frac{dh}{dt} \approx 0{,}32 \text{ m/min}",
        ),
        ("Le volume vaut pi sur douze fois h cube.", r"V = \frac{\pi}{12}\,h^3"),
        ("On dérive h au cube : trois h au carré.", r"(h^3)' = 3h^2"),
        ("Cent kilomètres par heure, c'est vingt-huit mètres par seconde.", r"27{,}8"),
    ]
    for say, tex in cases:
        assert eo.problems(_step((say, [_math(tex)]))) == [], say
    # a list announced as a whole, a label, a heading, a live value: never asked
    recap = {"type": "list", "id": "l", "items": ["Isoler x", "Vérifier"]}
    label = {"type": "text", "id": "lb", "text": "Louis XVI", "at": {"near": "roi"}}
    live = {"type": "text", "id": "v", "text": "h = {{h:1}} m"}
    heading = {"type": "text", "id": "h", "text": "**Le pipeline complet**"}
    for el in (recap, label, live, heading):
        step = _step(("Retenons la méthode.", [{"do": "draw", "el": el}]))
        assert eo.problems(step) == [], el["id"]


# --- 2. a result said is shown ---


def test_a_result_said_is_shown_in_the_same_beat_or_the_next() -> None:
    said = "Au final, le volume vaut pi sur douze h cube."
    vol = _math(r"V = \frac{\pi}{12}h^3")
    never = _step((said, []), ("Passons à la suite.", []))
    found = eo.problems(never)
    assert [p.beat for p in found] == ["beats[0]"]
    assert "says the result « pi sur douze h cube »" in found[0].msg
    assert eo.problems(_step((said, [vol]))) == []
    assert eo.problems(_step((said, []), ("Je l'écris au tableau.", [vol]))) == []
    late = _step((said, []), ("Une pause.", []), ("Voilà.", [vol]))
    assert [p.beat for p in eo.problems(late)][0] == "beats[0]"
    # already on the board in an earlier step; a question and a typical error never count
    before = [_step(("Le volume vaut pi sur douze h cube.", [vol]), sid="s2")]
    assert eo.problems(_step(("Le volume vaut toujours pi sur douze h cube.", [])), 0, before) == []
    assert eo.problems(_step(("Combien vaut V pour h égale deux ?", []))) == []
    assert eo.problems(_step(("On pourrait penser que r vaut trois mètres.", []))) == []


def test_in_the_stream_a_result_waits_for_the_next_beat_then_is_asked_to_it() -> None:
    said = ("Au final, le volume vaut pi sur douze h cube.", [])
    # F1: the last beat come so far may still be followed by the beat that shows it
    assert eo.problems(_step(said), 0, complete=False) == []
    # played, then a beat that does not show it: the beat after it is asked to write it
    found = eo.problems(_step(said, ("Passons à la suite.", [])), played=1)
    assert [p.beat for p in found] == ["beats[1]"] and "comes after beats[0]" in found[0].msg


# --- 3. never on the examples ---


def test_never_refused_on_the_hand_made_examples_and_the_recette() -> None:
    files = [*EXAMPLES_DIR.glob("*.json"), *recette.scenario_files(recette.SCENARIOS_DIR).values()]
    assert len(files) >= 20
    for path in files:
        raw = json.loads(path.read_text(encoding="utf-8"))
        steps = raw.get("steps", [])
        for k, step in enumerate(steps):
            assert eo.problems(step, 0, steps[:k]) == [], (path.name, step.get("id"))


def test_the_archived_cone_of_haiku_passes_and_the_bench_signal_uses_the_same_reading() -> None:
    raw = json.loads(CONE.read_text(encoding="utf-8"))
    steps = raw["steps"]
    assert all(eo.problems(s, 0, steps[:k]) == [] for k, s in enumerate(steps))
    bad = copy.deepcopy(steps)
    bad[3]["beats"][1]["say"] = "Voyons la suite."  # s3 writes V = 1/3 π r² h
    signals = montrer._q7_warnings(raw["header"], bad)
    assert any(w.startswith("ecrit_oral:") and "s3[1]" in w for w in signals)


def test_the_prompt_says_it_once_with_the_start() -> None:
    assert "L'écrit suit l'oral" in FIL_ECRIT_ORAL and "le suivant" in FIL_ECRIT_ORAL
    start = fil_start_message(LessonRequest("le cône", mode="exercise"), "interactif")
    assert FIL_ECRIT_ORAL in start


# --- 4. in a lesson au fil: refused once, then signalled ---


def _mute(step: dict) -> dict:
    """s2 of the reservoir with its last beat saying nothing of what it writes."""
    out = copy.deepcopy(step)
    out["beats"][3]["say"] = "Voilà, et maintenant une petite pause."
    return out


def _lesson(replies: list[str]):
    llm = ScriptedLLM(replies=replies)

    async def go():
        g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
        session = FilSession(LessonRequest(RESERVOIR["header"]["title"], "exercise"), "expose")
        _ = [e async for e in g.start(session)]
        await g.drain()
        out = await g.next_step(session, "s1", [])
        return g, out

    g, out = asyncio.run(go())
    return llm, g, out


def test_refused_once_then_repaired_in_a_lesson_au_fil() -> None:
    header, s1, s2, s3 = RESERVOIR["header"], *RESERVOIR["steps"][:3]
    llm, g, out = _lesson(
        [
            dumps({"header": header, "steps": [s1]}),
            dumps({"step": _mute(s2)}),
            dumps({"step": s2}),
            dumps({"step": s3}),
        ]
    )
    assert out["step"]["beats"][3]["say"] == s2["beats"][3]["say"]
    refused = [r for r in g.records if r.step == "s2" and r.outcome != "valide"]
    assert len(refused) == 1 and any("ecrit_oral" in m for m in refused[0].error_messages)
    asked = llm.requests[-1].messages[4].content  # the repair asked: the faulty beat only
    assert "ecrit_oral: beats[3]" in asked and "La vitesse de montée reste la même ?" in asked


def test_a_repair_that_fails_again_is_only_signalled() -> None:
    header, s1, s2, s3 = RESERVOIR["header"], *RESERVOIR["steps"][:3]
    llm, g, out = _lesson(
        [
            dumps({"header": header, "steps": [s1]}),
            dumps({"step": _mute(s2)}),
            dumps({"step": _mute(s2)}),
            dumps({"step": s3}),
        ]
    )
    assert out["step"]["id"] == "s2"  # let through, never a failed step
    assert out["step"]["beats"][3]["say"].startswith("Voilà")
    s2_records = [r for r in g.records if r.step == "s2"]
    assert [r.outcome for r in s2_records][-1] == "valide"
    assert sum(r.outcome != "valide" for r in s2_records) == 1


# --- 5. the number of a section title ---


def _sections(step: Step) -> list[str]:
    return [a.title for b in step.beats for a in b.do if getattr(a, "do", "") == "section"]


def test_a_section_carries_the_number_of_its_step_in_the_programme() -> None:
    raw = json.loads(CONE.read_text(encoding="utf-8"))
    s6 = Step.model_validate(raw["steps"][-1])
    assert _sections(s6) == ["5. Conclusion et vérification"]
    assert _sections(eo.numbered(s6, 7)) == ["7. Conclusion et vérification"]
    assert eo.numbered(s6, 5) is s6  # already right: unchanged
    two = Step.model_validate(
        {
            "id": "s4",
            "kind": "explain",
            "beats": [
                {"say": "On trace.", "do": [{"do": "section", "title": "5. 1) Tracer x(t)"}]},
                {"say": "Puis.", "do": [{"do": "section", "title": "3. Encore"}]},
                {"say": "Fin.", "do": [{"do": "section", "title": "À retenir"}]},
                {"say": "Et.", "do": [{"do": "section", "title": "2) Montrer que"}]},
            ],
        }
    )
    assert _sections(eo.numbered(two, 6)) == [
        "6. Tracer x(t)",  # R43: the number of the statement goes too
        "Encore",  # one step, one number
        "À retenir",
        "Montrer que",
    ]


def test_the_lesson_au_fil_numbers_the_section_as_the_programme() -> None:
    header, s1, s2, s3 = RESERVOIR["header"], *RESERVOIR["steps"][:3]
    wrong = copy.deepcopy(s2)
    for act in wrong["beats"][0]["do"]:
        if act.get("do") == "section":
            act["title"] = "5. L'eau monte"
    _, _, out = _lesson(
        [
            dumps({"header": header, "steps": [s1]}),
            dumps({"step": wrong}),
            dumps({"step": s3}),
        ]
    )
    titles = [a["title"] for b in out["step"]["beats"] for a in b["do"] if a["do"] == "section"]
    assert titles == ["2. L'eau monte"]
