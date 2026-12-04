"""S13q, point 0 bis: the opening steps the browser makes (web/src/lib/lesson/opening.ts) go
through the real preparation with extreme inputs. They are not written by the model, so the
check of the live generation never sees them (a real stop on 04/12: « steps[1]{programme}.
beats[0].say: String should have at most 400 characters »)."""

import pytest

from app.scenario.prepare import prepare_scenario
from app.voice.tutors import get_tutors, hello_text, start_texts, wait_text

TITLE_MAX = 120  # Header.title, Text.text of the title: opening.ts clips the provisional one
ITEMS_MAX = 8


def _plan_item(pid: str, title: str) -> dict:
    return {"id": pid, "title": title, "kind": "explain", "dur": 30}


def _accueil(hello: str, wait: str) -> dict:
    beats = [{"say": hello, "do": []}] + ([{"say": wait, "do": []}] if wait else [])
    return {"id": "accueil", "kind": "explain", "beats": beats}


def _programme(header: dict, start: list[str]) -> dict:
    """Mirror of `programme` in opening.ts."""
    items = [p["title"] for p in header["plan"]][:ITEMS_MAX]
    today = start[0] if start else ""
    plan = start[1] if len(start) > 1 else ""
    title = header["title"]
    return {
        "id": "programme",
        "kind": "explain",
        "beats": [
            {
                "say": today or f"Aujourd'hui, on voit : {title}.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "text",
                            "id": "g_titre",
                            "text": title,
                            "bold": True,
                            "size": "l",
                        },
                    }
                ],
            },
            {
                "say": plan or "Au programme.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "text",
                            "id": "g_prog_t",
                            "text": "**Au programme**",
                            "aside": True,
                        },
                    },
                    {
                        "do": "draw",
                        "el": {
                            "type": "list",
                            "id": "g_prog",
                            "ordered": True,
                            "items": items,
                            "aside": True,
                        },
                    },
                ],
            },
        ],
    }


def _opening(name: str | None, doc_title: str, header: dict | None, no_exercise: bool) -> dict:
    tutor = next(iter(get_tutors().tutors.values()))
    waits = list(tutor.relances.get("accueil", ())) or [wait_text(tutor)]
    wait = max(waits, key=len)  # the longest variant
    hello = hello_text(name)
    if header is None:  # provisional header: the title of the document, clipped as opening.ts does
        prov = {
            "version": 1,
            "lang": "fr",
            "layout": "cahier",
            "title": doc_title[:TITLE_MAX].strip() or "Leçon",
            "mode": "notion",
            "plan": [_plan_item("accueil", "Accueil")],
        }
        return {"header": prov, "steps": [_accueil(hello, wait)]}
    start = start_texts(
        header["title"],
        [p["title"] for p in header["plan"]],
        no_exercise=no_exercise,
        objectifs=header.get("objectifs"),
    )
    full = {
        **header,
        "plan": [
            _plan_item("accueil", "Accueil"),
            _plan_item("programme", "Programme"),
            *header["plan"],
        ],
    }
    return {"header": full, "steps": [_accueil(hello, wait), _programme(header, start)]}


LONG80 = "une partie au titre vraiment très long qui remplit tout ce que le format permet !!"[:80]
LONG_GOAL = (
    "la sous-notion au nom particulièrement long, celle qui remplit tout le champ" + "x" * 10
)[:80]


def _header(title: str, n_plan: int, goals: int) -> dict:
    return {
        "version": 1,
        "lang": "fr",
        "layout": "cahier",
        "title": title,
        "mode": "notion",
        "objectifs": [f"{LONG_GOAL[:76]} {i}" for i in range(goals)],
        "plan": [_plan_item(f"s{i + 1}", f"{LONG80[:77]} {i}") for i in range(n_plan)],
    }


@pytest.mark.parametrize(
    "name,doc_title,header,no_exercise",
    [
        ("Jean-Baptiste-Alexandre Dupont", "D" * 900, None, False),  # provisional header
        (None, "", None, False),
        ("Marie-Ève", "", _header("Anticonstitutionnellement : " * 5, 8, 8), True),
        ("Jean-Baptiste-Alexandre Dupont", "", _header("Les " + "réseaux " * 14, 8, 0), False),
        (None, "", _header("Un titre", 1, 8), True),
        (
            None,
            "",
            _header("Un titre", 30, 1),
            False,
        ),  # a long plan with many questions (mini-steps)
        (None, "", _header("A", 2, 0), False),
    ],
)
def test_extreme_openings_can_be_prepared(name, doc_title, header, no_exercise) -> None:
    if header is not None:
        header["title"] = header["title"][:TITLE_MAX]
    out = prepare_scenario(_opening(name, doc_title, header, no_exercise), partial=True)
    assert out["ok"], out.get("errors")
    assert out["layout"] is not None


def test_every_wait_sentence_of_every_tutor_fits_a_beat() -> None:
    for tutor in get_tutors().tutors.values():
        for kind, texts in tutor.relances.items():
            for text in texts:
                assert 0 < len(text) <= 400, (tutor, kind, text)


async def test_a_closed_annex_page_cancels_its_mini_step_and_keeps_the_plan() -> None:
    """S13q, point 1: the student closes the page while its mini-step is written: the call is
    cancelled, the plan and the steps are as before."""
    import asyncio

    from app.generation.fil import FilGenerator, FilSession
    from app.providers.simulated import ScriptedLLM
    from tests.test_fil import RAW
    from tests.test_generation import HAIKU, REQUEST, dumps, limited

    llm = ScriptedLLM(replies=[dumps({"header": RAW["header"], "steps": [RAW["steps"][0]]})])
    g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    plan = [p.id for p in session.header.plan]
    steps = [s.id for s in session.steps]
    started = asyncio.Event()

    async def hang(*args, **kwargs):
        started.set()
        await asyncio.Event().wait()

    g._write = hang  # the model writing, never done
    task = asyncio.create_task(g.ask(session, "s1", "pourquoi ?", [], cut=0))
    await started.wait()
    assert [p.id for p in session.header.plan] != plan  # the mini-step is in the plan meanwhile
    task.cancel()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert [p.id for p in session.header.plan] == plan
    assert [s.id for s in session.steps] == steps


async def test_a_failed_wait_sentence_never_mutes_the_hello(tmp_path) -> None:
    """S13q, point 5 (1 bis of S13o): « Bonjour » and the wait sentence are synthesized one by
    one; one failing leaves the other with its sound."""
    from app.providers.tts import FakeTTS, TTSRequest
    from app.providers.voices import get_voices
    from app.voice.lesson import LessonVoice, MemoryTtsJournal, VoiceCache
    from tests.test_s11d import limited as limited_tts

    class FailsOnWait(FakeTTS):
        async def synthesize(self, request: TTSRequest):
            if "prépare" in request.text:
                raise RuntimeError("provider down")
            return await super().synthesize(request)

    spec = get_voices()["speechify-romain"]
    v = LessonVoice(spec, limited_tts(FailsOnWait()), VoiceCache(tmp_path), MemoryTtsJournal())
    v.start("Bonjour Ana !", ["Installe-toi, je prépare le tableau."])
    got = await v.step_voice("_debut")
    assert got["beats"][0] is not None and got["beats"][0]["url"]
    assert got["beats"][1] is None
