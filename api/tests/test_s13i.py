"""S13i: the wait between steps measured as the player asks (step 2 as soon as step 1 starts)."""

from app.generation.fil_compare import between_wait, median


def test_step_2_asked_when_step_1_starts():
    # a call of 8 s: step 1 lasts 40 s, asked at its start: no wait
    assert between_wait(8.0, 40.0, first=True) == 0.0
    # the same call for a later step: asked 15 s before its end: no wait either
    assert between_wait(8.0, 40.0, first=False) == 0.0
    # a slow call (20 s): 5 s of wait after a later step, none after step 1
    assert between_wait(20.0, 40.0, first=False) == 5.0
    assert between_wait(20.0, 40.0, first=True) == 0.0
    # a short step (10 s): all of it
    assert between_wait(12.0, 10.0, first=False) == 2.0


def test_median():
    assert median([]) == 0.0
    assert median([3.0, 1.0, 2.0]) == 2.0
    assert median([1.0, 2.0, 3.0, 4.0]) == 2.5


# --- points 4 and 6: the level found by the model, two lessons for two modes -----------------
import copy  # noqa: E402
import json  # noqa: E402
from dataclasses import replace  # noqa: E402

from app.generation.fil import FilGenerator, FilSession  # noqa: E402
from app.generation.prompts import (  # noqa: E402
    LEVEL_FOUND,
    LessonRequest,
    lesson_message,
    level_length,
    plan_need,
    system_prompt,
)
from app.providers.simulated import ScriptedLLM, SimulatedLLM  # noqa: E402
from app.scenario.check import validate_header  # noqa: E402
from tests.test_fil import RESERVOIR  # noqa: E402
from tests.test_generation import HAIKU, limited  # noqa: E402

ELEC = (
    "On considère une ligne de transmission sans pertes d'impédance caractéristique Z_c, "
    "fermée sur une charge Z_L. Établir le coefficient de réflexion et le TOS."
)


def test_no_level_on_the_form_the_model_finds_it():
    msg = lesson_message(LessonRequest(ELEC, "notion"))
    assert f"niveau : {LEVEL_FOUND}" in msg
    assert "niveau : L3" in lesson_message(LessonRequest(ELEC, "notion", "L3"))
    prompt = system_prompt()
    for rule in ("licence", "master", "démonstrations", "domaine de validité", "approfondissement"):
        assert rule in prompt
    assert "programmes et notations français" in prompt


def test_level_raises_the_length():
    assert level_length("lycee", "court") == "court"
    assert level_length(None, None) is None
    assert level_length("licence", "court") == "moyen"
    assert level_length("licence", "long") == "long"
    assert level_length("master", "moyen") == "long"
    assert level_length("master", None) == "long"


def _header(niveau: str, length: str = "court") -> dict:
    h = copy.deepcopy(RESERVOIR["header"])
    h.update(niveau=niveau, length=length)
    return h


async def _start(niveau: str):
    raw = {"header": _header(niveau), "steps": [RESERVOIR["steps"][0]]}
    script = ScriptedLLM(replies=[json.dumps(raw)] * 3)
    llm = limited(script)
    g = FilGenerator(replace(HAIKU, forced=False), llm_for=lambda spec: llm)
    session = FilSession(LessonRequest(ELEC, "exercise"), "interactif")
    events = [e async for e in g.start(session)]
    await g.drain()
    return session, events, script


async def test_lycee_and_master_statements_give_different_levels_and_targets():
    lyc, _, script = await _start("lycee")
    mas, _, _ = await _start("master")
    assert "niveau : à déduire" in script.requests[0].messages[0].content
    assert lyc.header.niveau == "lycee" and lyc.header.length == "court"
    assert mas.header.niveau == "master" and mas.header.length == "long"  # one notch up and more
    assert plan_need(mas.header) > plan_need(lyc.header)


def test_header_accepts_the_level():
    h = validate_header(_header("prepa_bts_but"))
    assert h.niveau == "prepa_bts_but"


async def test_same_statement_two_modes_two_plans():
    """The mode reaches the model: « Une notion » and « Mon exercice » ask for two lessons."""
    notion = lesson_message(LessonRequest(ELEC, "notion"))
    exo = lesson_message(LessonRequest(ELEC, "exercise"))
    assert "mode : notion" in notion and "sans résoudre d'exercice" in notion
    assert "mode : exercise" in exo and "une section par question" in exo
    # the simulated model writes a lesson for each: two different plans
    plans = []
    for mode in ("notion", "exercise"):
        sim = SimulatedLLM()
        llm = limited(sim)
        g = FilGenerator(replace(HAIKU, forced=False), llm_for=lambda spec, llm=llm: llm)
        s = FilSession(LessonRequest(ELEC, mode), "interactif")
        [e async for e in g.start(s)]
        await g.drain()
        plans.append([p.title for p in s.header.plan])
        assert s.header.mode == mode
    assert plans[0] != plans[1]


# --- point 8a: the first name -----------------------------------------------------------------
from app.safety.names import check_name  # noqa: E402
from app.voice.tutors import hello_text  # noqa: E402


def test_first_name_checked_before_it_is_said():
    for bad in (
        "Hitler",
        "h1tler",
        "H i t l e r",
        "HÎTLER",
        "connard",
        "Pute",
        "fdp",
        "Marie salope",
    ):
        assert check_name(bad) == ("", True), bad
        assert hello_text(bad) == "Bonjour !"
    for good in ("Marie-Anne", "N'Golo", "Redouane", "Nazira", "Constance", "Anaïs"):
        assert check_name(good) == (good, False), good
    assert hello_text("Marie-Anne") == "Bonjour Marie-Anne !"
    assert check_name("") == ("", False)
    assert check_name("Jean2") == ("", True)  # letters only
    assert check_name("A" * 31) == ("", True)
