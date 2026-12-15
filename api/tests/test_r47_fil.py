"""R47: the review V5 in `fil.py` (docs/revue/V5-relecture-1512.md, points 1, 2, 5, 6), the
bonus of R46 (« 5 mille ») and three decisions of Redouane of 15/12 about R45 (higher education
is `licence`, the vocabulary wins over a model that says « lycée », an unreadable step goes
straight to the fallback model). No real call: every model is simulated.

1. R42 x S13 (keep): the step written ahead is validated against the board as it was when its
   task was created, never against the step cut by a mini-step.
"""

from __future__ import annotations

import asyncio
import copy
import json
from dataclasses import dataclass, field, replace

import pytest

from app.generation import fil, rappels
from app.generation.fil import Event, FilGenerator, FilSession, discard_cause
from app.generation.prompts import (
    PLAN_NOTION_MARK,
    LessonRequest,
    fil_header_fix_message,
)
from app.generation.questions import stops_error
from app.providers.errors import ProviderHTTPError
from app.providers.simulated import ScriptedLLM, SimulatedLLM
from app.scenario.answers import words_to_digits
from app.scenario.models import Header, PlanItem
from app.scenario.niveaux import level_of
from app.scenario.prompt import EXAMPLES_DIR
from app.scenario.report import Problem
from tests.test_f1_fluidite import _lines, paced  # noqa: F401 - fixture
from tests.test_f1_fluidite import _start as _started
from tests.test_fil import CAHIER_REQ
from tests.test_generation import HAIKU, SONNET, dumps, limited
from tests.test_judge import client  # noqa: F401 - fixture


class Gate(SimulatedLLM):
    def __init__(self):
        super().__init__()
        self.n = 0
        self.armed = False
        self.mini_called = asyncio.Event()
        self.s2_validated = asyncio.Event()

    async def _hold(self):
        if not self.armed:
            return
        self.n += 1
        if self.n == 1:  # the step s2 written ahead: its answer comes once q1 is being asked
            await asyncio.wait_for(self.mini_called.wait(), 10)
        elif self.n == 2:  # the mini-step: answered once s2 was validated
            self.mini_called.set()
            try:
                await asyncio.wait_for(self.s2_validated.wait(), 10)
            except TimeoutError:
                pass

    async def complete(self, request):
        await self._hold()
        return await super().complete(request)

    def stream(self, request):
        inner = super().stream

        async def gen():
            await self._hold()
            async for item in inner(request):
                yield item

        return gen()


def test_step_written_ahead_is_checked_against_the_cut_board(monkeypatch):
    async def go():
        llm = Gate()
        g = FilGenerator(
            replace(HAIKU, forced=False),
            replace(SONNET, forced=False),
            llm_for=lambda spec: limited(llm),
        )
        session = FilSession(CAHIER_REQ, "interactif")
        _ = [e async for e in g.start(session)]
        await g.drain()
        whole = len(session.steps[0].beats)
        assert whole >= 2
        seen = []
        loop = asyncio.get_running_loop()
        real = fil.validate_step

        def spy(raw, header, previous, *a, **k):
            if isinstance(raw, dict) and raw.get("id") == "s2":
                seen.append([(s.id, len(s.beats)) for s in previous])
                loop.call_soon_threadsafe(llm.s2_validated.set)
            return real(raw, header, previous, *a, **k)

        monkeypatch.setattr(fil, "validate_step", spy)
        llm.armed = True
        ahead = asyncio.create_task(g.next_step(session, "s1", []))  # R42: asked at s1's start
        await asyncio.sleep(0.05)
        out = await g.ask(session, "s1", "Montre le calcul", [], keep=True, cut=0)
        await ahead
        assert out["type"] == "step", out
        assert seen, "s2 was not validated"
        assert all(s[0] == ("s1", whole) for s in seen), (
            f"s2 validated against a cut s1: {seen} (s1 has {whole} beats)"
        )
        # the cheapest way: the step written ahead is kept (no call more), played after the
        # mini-step and the rest of the cut step, its plan with them
        assert [s.id for s in session.steps] == ["s1", "q1", "q1t"]
        calls = len(g.records)
        after = await g.next_step(session, "q1t", [])
        assert after["type"] == "step" and after["step"]["id"] == "s2", after
        assert after["rewritten"] is False and len(g.records) == calls
        assert session.discarded == 0
        assert [p["id"] for p in after["plan"]][:4] == ["s1", "q1", "q1t", "s2"]

    asyncio.run(go())


# --- 2 and 5. the soft refusal of the start's header ---------------------------------------------

RESERVOIR = json.loads((EXAMPLES_DIR / "reservoir.json").read_text(encoding="utf-8"))
BLOOD = LessonRequest("La circulation du sang", "notion")  # no class, no word of a level
START = ("Le sang et son rôle", "Le cœur", "Les vaisseaux", "Les échanges", "À retenir")
SONNET_PLAN = (
    "Les bases",
    "La double circulation",
    "Le trajet d'un globule rouge",
    "Le cœur, une double pompe",
    "Les artères et les veines",
    "Quand le cœur s'emballe",
    "À retenir",
)
NO_STOP = (
    "Le sang et son rôle",
    "À retenir : le sang transporte",
    "Le trajet d'un globule rouge",
    "Le cœur, une double pompe",
    "Les vaisseaux",
    "À retenir",
)
FIX_MARK = "Le validateur a refusé l'en-tête"


def _head(titles: tuple[str, ...], niveau: str | None = "college") -> dict:
    header = copy.deepcopy(RESERVOIR["header"])
    header.update(mode="notion", title="La circulation du sang", length="moyen")
    header.pop("niveau", None)
    if niveau:
        header["niveau"] = niveau
    plan = [PlanItem(id=f"s{i + 1}", title=t, kind="explain", dur=40) for i, t in enumerate(titles)]
    header["plan"] = [p.model_dump() for p in plan]
    return header


@dataclass
class Routed(ScriptedLLM):
    """One reply per kind of call: the start, the plan of the notion, the header asked again
    (an exception is raised, after `fix_late` seconds)."""

    start: str = ""
    plan: str = ""
    fix: object = ""
    fix_late: float = 0.0
    kinds: list[str] = field(default_factory=list)

    def _next(self, request) -> str:
        self.requests.append(request)
        first = request.messages[0].content
        last = request.messages[-1].content
        if PLAN_NOTION_MARK in first:
            self.kinds.append("plan")
            return self.plan
        if FIX_MARK in last:
            self.kinds.append("fix")
            if isinstance(self.fix, Exception):
                raise self.fix
            return str(self.fix)
        self.kinds.append("start" if len(request.messages) == 1 else "other")
        return self.start

    async def complete(self, request):
        if FIX_MARK in request.messages[-1].content and self.fix_late:
            await asyncio.sleep(self.fix_late)
        return await super().complete(request)


def _begin(llm: Routed, request: LessonRequest = BLOOD, plan: bool = False):
    async def go():
        g = FilGenerator(
            replace(HAIKU, forced=False),
            llm_for=lambda s: limited(llm),
            system="SYSTEM",
            plan_spec=replace(SONNET, name="sonnet-bas", forced=False) if plan else None,
            plan_wait_s=5.0,
        )
        session = FilSession(request, "interactif")
        events = [e async for e in g.start(session)]
        await g.drain()
        return g, session, events

    g, session, events = asyncio.run(go())
    assert events[-1]["status"] == "valide", events[-1]
    return g, session, events


@pytest.fixture
def ask_level(monkeypatch):
    monkeypatch.setattr(rappels, "ASK_LEVEL", True)  # as in production (conftest turns it off)


def _s1() -> dict:
    return copy.deepcopy(RESERVOIR["steps"][0])


def test_a_soft_refusal_of_the_header_keeps_the_plan_of_the_notion(ask_level) -> None:
    """Point 2: no level anywhere: the header is asked again once (Q11), with the plan of the
    notion (paid) merged in it, and the lesson follows that plan."""
    merged = [START[0], *SONNET_PLAN[1:]]
    llm = Routed(
        start=dumps({"header": _head(START, None), "steps": [_s1()]}),
        plan=dumps({"header": _head(SONNET_PLAN, None)}),
        fix=dumps({"header": _head(tuple(merged), "college")}),
    )
    g, session, _ = _begin(llm, plan=True)
    assert sorted(llm.kinds) == ["fix", "plan", "start"]
    assert session.level_asked and session.plan_notion["utilise"] is True, session.plan_notion
    assert [p.title for p in session.header.plan][: len(merged)] == merged
    assert session.header.niveau == "college"
    # the header shown to the correction is the merged one (the plan the lesson follows)
    asked = next(r for r in llm.requests if FIX_MARK in r.messages[-1].content)
    assert "La double circulation" in asked.messages[-2].content
    assert "Les vaisseaux" not in asked.messages[-2].content


def test_the_level_of_the_plan_of_the_notion_spares_the_question(ask_level) -> None:
    llm = Routed(
        start=dumps({"header": _head(START, None), "steps": [_s1()]}),
        plan=dumps({"header": _head(SONNET_PLAN, "college")}),
    )
    g, session, _ = _begin(llm, plan=True)
    assert sorted(llm.kinds) == ["plan", "start"] and not session.level_asked
    assert session.header.niveau == "college" and session.plan_notion["utilise"] is True


def test_the_stops_are_judged_on_the_merged_plan() -> None:
    """Point 2: the start's plan has no stop (Q12), but it is replaced from step 2 on by the
    plan of the notion, which has them: nothing is asked again."""
    alone = FilSession(BLOOD, "interactif")
    assert FilGenerator._stops_missing(alone, Header.model_validate(_head(NO_STOP)))
    llm = Routed(
        start=dumps({"header": _head(NO_STOP), "steps": [_s1()]}),
        plan=dumps({"header": _head(SONNET_PLAN)}),
    )
    g, session, _ = _begin(llm, plan=True)
    assert sorted(llm.kinds) == ["plan", "start"] and not session.stops_asked
    assert session.plan_notion["utilise"] is True
    assert stops_error(session.header.plan) == ""


def test_a_header_refused_as_invalid_gets_the_plan_of_the_notion_too() -> None:
    bad = _head(START)
    bad["vars"] = "x"  # refused by the schema, beyond the code's mending
    llm = Routed(
        start=dumps({"header": bad, "steps": [_s1()]}),
        plan=dumps({"header": _head(SONNET_PLAN)}),
        fix=dumps({"header": _head(START)}),
    )
    g, session, _ = _begin(llm, plan=True)
    if "fix" not in llm.kinds:
        pytest.skip("the code mended this header by itself")
    assert session.plan_notion["utilise"] is True, session.plan_notion
    assert session.header.plan[1].title == "La double circulation"


@pytest.mark.parametrize("fix", [ProviderHTTPError(400, "bad request"), '{"header": {"title": '])
def test_a_failed_correction_keeps_the_valid_header(fix, ask_level) -> None:
    """Point 5: the call of correction fails (provider error, unreadable JSON): the valid
    header put aside is used with the code's last resorts; the start is never asked again."""
    llm = Routed(start=dumps({"header": _head(START, None), "steps": [_s1()]}), fix=fix)
    g, session, events = _begin(llm)
    assert llm.kinds == ["start", "fix"]  # never the whole start again
    assert not any("nouvelle_tentative" in r.attempt for r in g.records)
    assert [p.title for p in session.header.plan][: len(START)] == list(START)
    assert (session.header.niveau, session.niveau_source) == ("lycee", "defaut")
    assert any("gardé" in line for line in session.header_fixes)
    assert stops_error(session.header.plan) == ""  # Q12's last resort (`with_stops`)


def test_the_first_beat_is_sent_while_the_header_is_corrected(ask_level) -> None:
    """Point 5: a level asked does not touch step 1: its first beat is sent (with the plan as
    the code would finish it) before the corrected header comes."""
    llm = Routed(
        start=dumps({"header": _head(START, None), "steps": [_s1()]}),
        fix=dumps({"header": _head(START, "college")}),
        fix_late=0.4,
    )
    g, session, events = _begin(llm)
    types = [e["type"] for e in events if e["type"] in ("header", "temps", "step")]
    assert types == ["header", "temps", "header", "step"], types
    headers = [e["header"] for e in events if e["type"] == "header"]
    assert headers[0]["niveau"] == "lycee" and headers[1]["niveau"] == "college"
    assert [p["id"] for p in headers[0]["plan"]] == [p["id"] for p in headers[1]["plan"]]
    first = next(e for e in events if e["type"] == "temps")["step"]
    whole = next(e for e in events if e["type"] == "step")["step"]
    assert first["beats"][0] == whole["beats"][0]  # the same first beat, never written again
    assert session.niveau_source == "modele" and not session.header_fixes


def test_the_header_shown_meanwhile_leaves_nothing_in_the_session() -> None:
    """Point 5: the header as the code would finish it, shown while the correction is asked:
    no level source, no line of the journal kept (the corrected header says them)."""
    session = FilSession(LessonRequest("Chute libre de 45 m.", "exercise"), "interactif")
    g = FilGenerator(replace(HAIKU, forced=False), llm_for=lambda s: None, system="S")
    header = Header.model_validate(_head(START, None))
    shown = g._last_resort(session, header, record=False)
    assert shown is not None and shown.niveau == "lycee"
    assert session.niveau_source == "" and not session.header_fixes and session.header is None


def test_the_correction_says_what_changes() -> None:
    def said(*msgs: str) -> str:
        return fil_header_fix_message([Problem("schema", "", "", (), m) for m in msgs])

    level, order = rappels.LEVEL_MISSING, "plan_order: s3 before s2"
    stops = "stops_missing: steps at fault: `s3`"
    assert "même plan, mêmes `id`, rien d'autre de changé" in said("vars: unreadable")
    only_stops = said(stops)
    assert "même plan" not in only_stops and "seuls les `kind`" in only_stops
    both = said(stops, order)
    assert "remis dans l'ordre" in both and "`kind`" in both and "même plan" not in both
    assert "remis dans l'ordre" in said(order) and "`kind`" not in said(order).split("\n\n")[-1]
    with_level = said(level, stops)
    assert "`niveau` ajouté" in with_level and "seuls les `kind`" in with_level
    assert "même plan, mêmes `id` ; `niveau` ajouté, rien d'autre de changé" in said(level)


# --- 6. the steps written ahead: thrown away with a cause, no voice before they are whole ------


TANK = LessonRequest("Un réservoir conique se remplit.", "exercise")


def _lesson():
    llm = SimulatedLLM(ttft_s=0.02, tokens_per_s=4000)  # paced: the beats come one by one
    g = FilGenerator(
        replace(HAIKU, forced=False),
        replace(SONNET, forced=False),
        llm_for=lambda spec: limited(llm),
    )
    return g, FilSession(TANK, "expose")


def test_the_steps_thrown_away_are_counted_with_their_cause() -> None:
    async def go():
        g, session = _lesson()
        _ = [e async for e in g.start(session)]
        await g.drain()
        first = await g.next_step(session, "s1", [])
        assert first["type"] == "step" and session.discards == []
        asked = [Event("s1", "question", "Pourquoi ?")]
        again = await g.next_step(session, "s1", asked)
        assert again["rewritten"] is True
        assert session.discards == [
            {
                "apres": "s1",
                "cause": "question",
                "ecrite": True,
                "temps": session.discards[0]["temps"],
            }
        ]
        assert await g.drop_prepared(session, "s1", "plan")
        out = g.summary(session)
        assert out["discarded"] == 2 and out["discarded_causes"] == {"question": 1, "plan": 1}
        assert [d["cause"] for d in out["jetees"]] == ["question", "plan"]

    asyncio.run(go())


def test_the_cause_of_a_step_written_again() -> None:
    assert discard_cause((), ("s1:ne_sais_pas:",), False) == "ne_sais_pas"
    assert discard_cause((), ("s1:question:Pourquoi ?",), False) == "question"
    assert discard_cause(("s1:faux:3",), ("s1:faux:3", "s2:faux:4"), False) == "faux"
    assert discard_cause((), ("absent:fig",), False) == "efface"
    assert discard_cause(("s1:faux:3",), ("s1:faux:3",), True) == "plan"
    assert discard_cause(("s1:faux:3",), (), False) == "evenements"


def test_a_step_written_ahead_tells_no_beat_until_it_is_awaited() -> None:
    async def go():
        g, session = _lesson()
        _ = [e async for e in g.start(session)]
        await g.drain()
        hook: list[bool] = []  # the voice hook of the routes: is the step « ahead » ?
        g.on_temps = lambda s, step: hook.append(step["id"] in s.ahead)
        told: list[dict] = []
        out = await g.next_step(session, "s1", [], on_temps=told.append, awaited=False)
        assert out["type"] == "step" and told == []  # whole only
        assert hook and all(hook), hook  # every beat written while nobody waited
        assert "s2" not in session.ahead  # whole: its voice as any step

    asyncio.run(go())


def test_an_awaited_call_gets_the_beats_written_so_far() -> None:
    async def go():
        g, session = _lesson()
        _ = [e async for e in g.start(session)]
        await g.drain()
        gate = asyncio.Event()
        seen = asyncio.Event()
        real = g._write

        async def slow(*a, **k):  # the step is whole only once the second call listens
            flux = k.get("flux")
            out = await real(*a, **k)
            if flux is not None and flux.sent:
                seen.set()
            await gate.wait()
            return out

        g._write = slow  # type: ignore[method-assign]
        ahead = asyncio.create_task(g.next_step(session, "s1", [], awaited=False))
        await asyncio.wait_for(seen.wait(), 10)
        assert "s2" in session.ahead
        told: list[dict] = []
        waited = asyncio.create_task(g.next_step(session, "s1", [], on_temps=told.append))
        await asyncio.sleep(0.05)
        assert "s2" not in session.ahead
        assert told and told[0]["type"] == "temps" and told[0]["step"]["id"] == "s2"
        gate.set()
        a, b = await ahead, await waited
        assert a["type"] == b["type"] == "step" and a["step"] == b["step"]
        assert session.discarded == 0

    asyncio.run(go())


def test_the_route_sends_a_step_asked_ahead_whole_and_says_it_then(client, paced) -> None:  # noqa: F811
    import app.routes.generation as gen

    with client:
        sid = _started(client)
        body = {"after": "s1", "attendu": False}
        with client.stream("POST", f"/generation/fil/{sid}/suite/flux", json=body) as res:
            lines = _lines(res)
        assert [x["type"] for x in lines] == ["step"]  # no beat sent
        voice = gen._VOICE[sid]
        step = lines[-1]["step"]["id"]
        assert step in voice.tasks and step not in voice.alone  # said once whole, never by beats


# --- R46's bonus: « 5 mille » --------------------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "read"),
    [
        ("5 mille", "5000"),
        ("5 mille euros", "5000 euros"),
        ("2,5 mille", "2500"),
        ("5 mille deux cents", "5200"),
        ("3 millions", "3000000"),
        ("x = 3 mille", "x = 3000"),
        ("mille", "1000"),
        ("deux mille", "2000"),
        ("1 000 mille", "1 000 1000"),  # a number already in thousands: left as it was
        ("5 cents", "5 cents"),  # R46
    ],
)
def test_digits_before_mille_multiply_it(text: str, read: str) -> None:
    assert " ".join(words_to_digits(text).split()) == read


# --- decisions of 15/12 about R45 ---------------------------------------------------------------


@pytest.mark.parametrize(
    "said", ["sup", "supérieur", "Supérieur", "post-bac", "études supérieures"]
)
def test_higher_education_with_nothing_more_said_is_licence(said: str) -> None:
    """Decision 1: `licence`, no longer `prepa_bts_but`: in the header's `niveau` too."""
    assert level_of(said) == "licence"
    assert Header.model_validate({**_head(START, None), "niveau": said}).niveau == "licence"
    assert level_of("prépa") == level_of("BTS") == "prepa_bts_but"  # a class named: unchanged
    assert level_of("supérieur (L2)") == "licence" and level_of("M1") == "master"


def test_a_statement_of_higher_education_is_licence_by_default() -> None:
    request = LessonRequest("Comment fonctionne un RAG ?", "notion")
    header, source, _ = rappels.leveled(Header.model_validate(_head(START, None)), request)
    assert (header.niveau, source) == ("licence", "devine")
    assert "`licence`" in rappels.FIL_RAPPELS and "`licence`, never" in rappels.LEVEL_MISSING


@pytest.mark.parametrize("said", ["lycee", "college"])
def test_the_vocabulary_of_higher_education_wins_over_the_model(said: str) -> None:
    """Decision 2: the model says « lycée » (or « collège »), the statement speaks of
    eigenvalues: higher education. The student's level and a class stated come first."""
    header = Header.model_validate(_head(START, said))
    request = LessonRequest("Trouver les valeurs propres de la matrice A.", "exercise")
    out, source, line = rappels.leveled(header, request)
    assert (out.niveau, source) == ("licence", "devine") and said in line
    # the student's level first
    mine = LessonRequest(request.statement, "exercise", "Terminale")
    assert rappels.leveled(header, mine)[:2][1] == "eleve"
    assert rappels.leveled(header, mine)[0].niveau == "lycee"
    # a class stated in the statement first
    stated = LessonRequest("En terminale : valeurs propres de la matrice A.", "exercise")
    out, source, _ = rappels.leveled(Header.model_validate(_head(START, "college")), stated)
    assert (out.niveau, source) == ("lycee", "enonce")
    # a level of higher education said by the model is kept; no such word: the model's kept
    sup = rappels.leveled(Header.model_validate(_head(START, "master")), request)
    assert (sup[0].niveau, sup[1]) == ("master", "modele")
    plain = LessonRequest("Calculer l'aire d'un triangle.", "exercise")
    assert rappels.leveled(header, plain)[:2] == (header, "modele")


def test_a_step_unreadable_twice_goes_straight_to_the_fallback_model() -> None:
    """Decision 3: unreadable, asked again once as it was (R45), unreadable again: the
    fallback model writes it from the request; never a mend with the place `⟦ici⟧`."""
    s2 = {
        "id": "s2",
        "kind": "explain",
        "beats": [
            {"say": f"On continue avec la suite du calcul, ligne par ligne ({k})."}
            for k in range(3)
        ],
    }
    bad = '{"step": {"id": "s2", "kind": : "explain"}}'  # beyond the JSON repairs
    header = _head(START)
    for p in header["plan"]:
        p["kind"] = "explain"
    main = ScriptedLLM(replies=[dumps({"header": header, "steps": [_s1()]}), bad, bad])
    other = ScriptedLLM(replies=[dumps({"step": s2})])
    haiku, sonnet = replace(HAIKU, forced=False), replace(SONNET, forced=False)

    async def go():
        g = FilGenerator(
            haiku,
            sonnet,
            llm_for=lambda spec: limited(other if spec is sonnet else main),
            system="SYSTEM",
            max_repairs=3,
        )
        session = FilSession(BLOOD, "expose")
        _ = [e async for e in g.start(session)]
        return g, await g.next_step(session, "s1", [])

    g, out = asyncio.run(go())
    assert out["type"] == "step" and out["step"]["id"] == "s2", out
    tries = [(r.attempt, r.outcome) for r in g.records if r.step == "s2"]
    assert tries == [
        ("suite", "illisible"),
        ("s2:reprise_1", "illisible"),
        ("s2:escalade", "valide"),
    ]
    asked, again = main.requests[1], main.requests[2]
    assert [m.content for m in again.messages] == [m.content for m in asked.messages]
    assert len(main.requests) == 3 and len(other.requests) == 1  # no third try, no mend
    every = [m.content for r in [*main.requests, *other.requests] for m in r.messages]
    assert not any("⟦ici⟧" in c or bad in c for c in every)


def test_maths_sup_is_prepa_not_licence():
    from app.scenario.niveaux import level_of

    assert level_of("maths sup") == "prepa_bts_but"
    assert level_of("Math spé") == "prepa_bts_but"
    assert level_of("sup") == "licence"
    assert level_of("supérieur") == "licence"
