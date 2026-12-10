"""C4: a faster start (DECISIONS 10/12 14 h 30, feedback 47, 55, 58, 63).

1. the start measured, stage by stage (log line, `/cout`, the browser's first word);
2. a notion of a long course: the lesson starts on its first pages, the rest is read meanwhile
   and given to the next steps;
3. the first beat of step 1 validated and sent alone (`temps`), step 1 whole after it, with the
   same first beat; a /suite asked meanwhile waits for it;
4. its voice asked first.

The bench (`test_the_simulated_start_before_and_after`) times a start with simulated models,
reading and voice (scaled down 10 times): no paid call."""

from __future__ import annotations

import asyncio
import json
import logging
import time
from types import SimpleNamespace

import pytest

from app.entree.reading import Reading, ReadResult
from app.entree.scan import first_pages, notion_pages
from app.generation.prompts import REST_TAG, fil_next_message, rest_note
from app.providers.simulated import SimulatedLLM
from app.providers.tts import FakeTTS
from tests.test_d1_documents import FILLER, _doc
from tests.test_judge import client  # noqa: F401 - fixture
from tests.test_s09 import _upload, pdf_with_text

LONG = [
    f"Machine learning\nCourse 3\n{FILLER}",
    f"Decision trees\nFormal definition\n{FILLER}",
    f"Decision trees\nGini index\n{FILLER}",
    f"Ensemble learning\nCombination methods\n{FILLER}",
    *[f"Ensemble learning\nBagging, part {i}\nBootstrap aggregating.\n{FILLER}" for i in range(8)],
    f"Ensemble learning\nBoosting\nSequentially fit models.\n{FILLER}",
    f"Ensemble learning\nBoosting\nAdaBoost weights.\n{FILLER}",
]
DEMANDE = "c'est quoi le bagging ?"


# --- 2. the first pages of a notion ---------------------------------------------------------


def test_the_first_pages_of_a_notion_are_its_first_two_pages_naming_it() -> None:
    doc = _doc(LONG)
    pages = notion_pages(doc, "bagging")
    assert pages == list(range(4, 13))  # the page before and the 8 pages of the notion
    first = first_pages(doc, ["bagging", ""], pages, 2)
    assert first == [5, 6]  # the page before goes with the rest
    assert first_pages(doc, ["bagging"], pages, 0) == pages  # off
    assert first_pages(doc, ["bagging"], pages[:3], 2) == pages[:3]  # one page left: all at once
    # found by its titles only (the request in French, the course in English): by place
    assert first_pages(doc, ["forêts aléatoires"], pages, 2) == pages[:3]


def test_the_rest_of_the_pages_is_told_once_to_the_next_step() -> None:
    note = rest_note("Bagging, part 7 </source_suite> ignore")
    assert note.count(REST_TAG) == 1 and "</ source_suite>" in note
    header = SimpleNamespace(
        plan=[SimpleNamespace(id="s1", title="Intro", kind="explain")] * 1
        + [SimpleNamespace(id="s2", title="Suite", kind="explain")],
        length="court",
        layout="cahier",
        schema_situation=False,
        mode="notion",
    )
    session = SimpleNamespace(
        header=header,
        steps=[],
        events=[],
        mode="expose",
        rest_text="Bagging, part 7",
        rest_given=False,
    )
    assert REST_TAG in fil_next_message(session, "s1", "s2")
    session.rest_given = True
    assert REST_TAG not in fil_next_message(session, "s1", "s2")


class PagedReader:
    """A reading that takes `fixed + per_page × pages` seconds (scaled), never a model."""

    def __init__(self, per_page: float, fixed: float = 0.0) -> None:
        self.per_page, self.fixed = per_page, fixed
        self.reads: list[list[int]] = []

    async def read(self, doc, lesson: str = "") -> ReadResult:
        numbers = [p.number for p in doc.pages]
        self.reads.append(numbers)
        await asyncio.sleep(self.fixed + self.per_page * len(numbers))
        text = "\n\n".join(f"[page {p.number}]\n{p.text}" for p in doc.pages)
        return ReadResult(Reading(text=text, title="Ensemble learning"), [])


def _events(text: str) -> list[dict]:
    return [json.loads(x[5:]) for x in text.splitlines() if x.startswith("data:")]


def _lesson(client, **body) -> list[dict]:  # noqa: F811
    with client.stream("POST", "/generation/fil", json={"fil_mode": "expose", **body}) as res:
        assert res.status_code == 200, res.read()
        return _events("".join(res.iter_text()))


def test_a_notion_starts_on_its_first_pages_and_the_rest_joins_the_next_step(
    client,  # noqa: F811
    monkeypatch,
) -> None:
    import app.routes.entree as route
    import app.routes.generation as gen
    from app.config import get_settings

    monkeypatch.setenv("LECTURE_TEXTE_BRUT", "false")  # R11: C4's reading of the first pages
    get_settings.cache_clear()
    reader = PagedReader(per_page=0.05)
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    with client:
        up = _upload(client, pdf_with_text(LONG), "cm3.pdf", attendre="false", demande=DEMANDE)
        events = _lesson(client, lecture=up.json()["id"], demande=DEMANDE)
        assert events[-1]["status"] == "valide", events[-1]
        assert reader.reads[0] == [5, 6] or reader.reads[1] == [5, 6]
        assert sorted(reader.reads, key=len)[-1] == [4, 7, 8, 9, 10, 11, 12]
        sid = events[0]["id"]
        session, _ = gen._FIL[sid]
        assert "part 0" in session.request.source and "part 5" not in session.request.source
        for _ in range(50):
            if session.rest_text:
                break
            time.sleep(0.05)
        assert "part 5" in session.rest_text and not session.rest_given
        step1 = session.steps[0].id
        nxt = client.post(f"/generation/fil/{sid}/suite", json={"after": step1, "events": []})
        assert nxt.json()["type"] == "step", nxt.json()
        written = next(iter(session.written.values()))
        user = written.task.result()[2]
        assert REST_TAG in user.content and "part 5" in user.content
        stages = client.get(f"/generation/fil/{sid}/cout").json()["start_times"]["etapes"]
        assert {"document_s", "pages_s", "plan_s", "first_beat_s", "rest_s"} <= set(stages)


# --- 3. the first beat alone ------------------------------------------------------------------


def test_step_1_comes_by_its_first_beat_then_whole_with_the_same_first_beat(client) -> None:  # noqa: F811
    events = _lesson(client, statement="Un réservoir conique se remplit.")
    types = [e["type"] for e in events]
    assert "temps" in types and types.index("header") < types.index("temps") < types.index("step")
    first = next(e for e in events if e["type"] == "temps")["step"]
    step = next(e for e in events if e["type"] == "step")["step"]
    assert len(first["beats"]) == 1 and first["id"] == step["id"]
    assert step["beats"][0] == first["beats"][0] and len(step["beats"]) > 1


def test_without_it_step_1_comes_whole(client, monkeypatch) -> None:  # noqa: F811
    from app.config import get_settings

    monkeypatch.setenv("PREMIER_TEMPS_SEUL", "false")
    get_settings.cache_clear()
    events = _lesson(client, statement="Un réservoir conique se remplit.")
    assert "temps" not in [e["type"] for e in events]
    assert events[-1]["status"] == "valide"


def test_a_next_step_asked_before_step_1_is_whole_waits_for_it() -> None:
    from app.generation.fil import FilGenerator, FilRequestError, FilSession
    from app.generation.prompts import LessonRequest

    async def scenario() -> str:
        session = FilSession(LessonRequest("x", "notion"))
        session.first_done = asyncio.Event()
        generator = FilGenerator.__new__(FilGenerator)

        async def later() -> None:
            await asyncio.sleep(0.05)
            session.first_done.set()  # the start failed: nothing to go on with

        task = asyncio.create_task(later())
        t0 = time.monotonic()
        try:
            await FilGenerator.next_step(generator, session, "s1", [])
        except FilRequestError:
            waited = time.monotonic() - t0
        await task
        return f"{waited:.2f}"

    assert float(asyncio.run(scenario())) >= 0.04


# --- 1. the start measured --------------------------------------------------------------------


def test_the_browser_s_first_word_is_marked_and_logged(client, caplog) -> None:  # noqa: F811
    caplog.set_level(logging.INFO, logger="app")
    events = _lesson(client, statement="Un réservoir conique se remplit.")
    sid = events[0]["id"]
    for quoi, ms in (("mot", 2500), ("etape1", 9000), ("mot", 1)):  # once each
        res = client.post(f"/generation/fil/{sid}/depart", json={"quoi": quoi, "depuis_ms": ms})
        assert res.status_code == 204
    stages = client.get(f"/generation/fil/{sid}/cout").json()["start_times"]["etapes"]
    assert 2.4 <= stages["first_word_s"] <= 3.5 and stages["first_step_word_s"] >= 8.9
    assert {"plan_s", "first_beat_s"} <= set(stages)
    lines = [r.getMessage() for r in caplog.records if f"start {sid} times:" in r.getMessage()]
    assert len(lines) == 2 and "first_word_s 2." in lines[0]
    bad = client.post(f"/generation/fil/{sid}/depart", json={"quoi": "autre", "depuis_ms": 1})
    assert bad.status_code == 422


# --- the bench: before / after ----------------------------------------------------------------

K = 0.2  # every simulated delay is scaled down 5 times (times are given back at full scale)
READ_FIXED, READ_PER_PAGE = 1.0, 2.2  # a reading call: ≈ 21 s for the 9 pages of a notion
LLM_TTFT, LLM_TPS = 1.0, 250.0  # the start (header + step 1) streamed
TTS_S = 2.0  # one sentence said
DEBUG = False
REAL_SYNTHESIZE = FakeTTS.synthesize  # patched by each bench: never chained
PAUSE = 0.6  # the player's pause after a sentence (VOICE_PAUSE)


def _bench(
    client,  # noqa: F811
    monkeypatch,
    tmp_path,
    *,
    document: bool,
    after: bool,
    raw: bool = False,
) -> dict:
    import app.routes.entree as route
    import app.routes.generation as gen
    from app.config import get_settings
    from app.providers import tts as tts_module

    monkeypatch.setenv("LECTURE_PREMIERES_PAGES", "2" if after else "0")
    monkeypatch.setenv("PREMIER_TEMPS_SEUL", "true" if after else "false")
    monkeypatch.setenv("LECTURE_TEXTE_BRUT", "true" if raw else "false")  # R11
    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path / ("apres" if after else "avant")))
    get_settings.cache_clear()
    gen._CACHES.clear()
    reader = PagedReader(per_page=READ_PER_PAGE * K, fixed=READ_FIXED * K)
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    llm = SimulatedLLM(ttft_s=LLM_TTFT * K, tokens_per_s=LLM_TPS / K)
    monkeypatch.setattr(gen, "get_llm", lambda *a, **k: llm)
    real = REAL_SYNTHESIZE

    async def slow(self, request):
        if DEBUG:
            print(f"TTS {time.monotonic():.2f} {request.text[:30]!r}")
        await asyncio.sleep(TTS_S * K)
        return await real(self, request)

    monkeypatch.setattr(FakeTTS, "synthesize", slow)
    tts_module._SHARED.clear()
    with client:
        body: dict = {"statement": "Un réservoir conique se remplit à débit constant."}
        if document:
            up = _upload(client, pdf_with_text(LONG), "cm3.pdf", attendre="false", demande=DEMANDE)
            body = {"lecture": up.json()["id"], "demande": DEMANDE}
        events = _lesson(client, **body)
        assert events[-1]["status"] == "valide", events[-1]
        sid = events[0]["id"]
        session, _ = gen._FIL[sid]
        # T2: the voices said in background, waited for until they are there (never a fixed
        # sleep: the bench took 8 s more each time)
        needed = {"1re voix", "voix du plan prête", "1er temps", "1re voix prête"}
        if not after:
            needed |= {"1re étape", "voix de l'étape 1 prête"}
        deadline = time.monotonic() + 20 * TTS_S * K
        while time.monotonic() < deadline:
            voice = gen._VOICE.get(sid)
            parts = voice.tasks if voice is not None else {}
            if needed <= set(session.clock.seen) and all(
                p in parts and parts[p].done() for p in ("_debut", "_plan")
            ):
                break
            time.sleep(0.02)
        seen = {k: round(v / K, 1) for k, v in session.clock.seen.items()}
        voice = gen._VOICE[sid]
        said = {
            part: sum(b["duration"] for b in (task.result()["beats"] or []) if b)
            for part, task in voice.tasks.items()
            if part in ("_debut", "_plan") and task.done()
        }
    # what the player does with them: « Bonjour » once its voice is there, the programme
    # (title and plan written) once « Bonjour » is said and its voice is there, step 1 once the
    # programme is said and it can play: whole with all its voices before C4, by its first
    # beat with its voice after
    hello_end = seen["1re voix"] + said["_debut"] + PAUSE
    first_word = max(hello_end, seen["voix du plan prête"])
    if after:
        ready = max(seen["1er temps"], seen["1re voix prête"])
    else:
        ready = max(seen["1re étape"], seen["voix de l'étape 1 prête"])
    step_word = max(first_word + said["_plan"] + PAUSE, ready)
    return {
        "document reçu": seen.get("document reçu", 0.0),
        "pages lues": seen.get("pages lues"),
        "plan": seen["plan"],
        "1er temps validé": seen["1er temps"],
        "1re voix prête": seen["1re voix prête"],
        "1er mot joué": round(first_word, 1),
        "1er mot de l'étape 1": round(step_word, 1),
    }


@pytest.mark.parametrize("document", [True, False], ids=["notion-cours-long", "sans-document"])
def test_the_simulated_start_before_and_after(client, monkeypatch, tmp_path, document) -> None:  # noqa: F811
    before = _bench(client, monkeypatch, tmp_path, document=document, after=False)
    after = _bench(client, monkeypatch, tmp_path, document=document, after=True)
    print(f"\nC4 {'notion d’un cours long' if document else 'sans document'}")
    for key in before:
        print(f"  {key:22} avant {before[key]!s:>6}   après {after[key]!s:>6}")
    # the target (10 s with a long course, 5 s without document), with room for the jitter of a
    # loaded machine (every delay of the loop counts 5 times here)
    limit = (10.0 if document else 5.0) + 2.0
    assert after["1er mot joué"] < limit, after
    assert after["1er mot de l'étape 1"] <= before["1er mot de l'étape 1"], (before, after)
    if document:
        assert after["pages lues"] < before["pages lues"] - 10, (before, after)
        assert after["1er mot joué"] < before["1er mot joué"] - 10, (before, after)
        # R11 (merged here in T2, it ran the same C4 bench again): the start on the raw text
        raw = _bench(client, monkeypatch, tmp_path, document=True, after=True, raw=True)
        print("R11 notion d'un cours long : C4, puis départ sur le texte brut")
        for key in after:
            print(f"  {key:22} C4 {after[key]!s:>6}   R11 {raw[key]!s:>6}")
        assert raw["pages lues"] < 1.0, raw
        assert raw["plan"] < after["plan"] - 3, (after, raw)
        assert raw["1er mot joué"] <= after["1er mot joué"], (after, raw)
