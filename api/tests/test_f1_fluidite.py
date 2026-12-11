"""F1: every step (and every mini-step) beat by beat, as soon as each beat is ready.

Simulated only (no real call): the simulated model is paced so that a step takes a while to
come; the beats of the step come before it, each a prefix of the whole step, which always
starts with the beats already sent.
"""

from __future__ import annotations

import json

import pytest

from app.generation.flux import BeatStream, Flux, with_sent_beats
from app.providers.simulated import SimulatedLLM
from tests.test_judge import client  # noqa: F401 - fixture


def _feed(text: str, size: int = 7) -> list:
    stream = BeatStream()
    out: list = []
    for i in range(0, len(text), size):
        out += stream.feed(text[i : i + size])
    return out


# --- the stream of beats ----------------------------------------------------------------------


def test_each_beat_of_a_step_answer_closes_alone_whatever_the_chunks() -> None:
    beats = [
        {
            "say": "Un { et un } dans le texte",
            "do": [{"do": "draw", "el": {"id": "t", "text": "}"}}],
        },
        {"say": 'Des "guillemets" \\ et une barre', "do": []},
    ]
    answer = json.dumps({"step": {"id": "s2", "kind": "explain", "beats": beats}, "plan": []})
    for size in (1, 3, 50, 10_000):
        assert _feed(answer, size) == beats
    start = json.dumps({"header": {"plan": [{"beats": [1]}]}, "steps": [{"beats": beats}]})
    assert _feed(start) == beats  # the start's answer too, never the header's lists


def test_a_beat_that_does_not_parse_is_told_as_none() -> None:
    stream = BeatStream()
    assert stream.feed('{"step": {"beats": [{"say": "a" "do": []}') == [None]


def test_the_beats_sent_are_kept_word_for_word_in_the_whole_step() -> None:
    sent = [{"say": "Un.", "do": []}, {"say": "Deux.", "do": []}]
    same = {"id": "s2", "beats": [*sent, {"say": "Trois.", "do": []}]}
    assert with_sent_beats(same, sent) == (same, [])
    rewritten = {"id": "s2", "beats": [{"say": "Un !", "do": []}, {"say": "Trois.", "do": []}]}
    step, lines = with_sent_beats(rewritten, sent)
    assert step["beats"][:2] == sent and lines


def test_a_listener_gets_the_last_step_published_at_once() -> None:
    flux = Flux()
    got: list = []
    flux.publish({"say": "a"}, "s-1", 0.1)
    remove = flux.listen(got.append)
    flux.publish({"say": "b"}, "s-2", 0.2)
    remove()
    flux.publish({"say": "c"}, "s-3", 0.3)
    assert got == ["s-1", "s-2"] and flux.first_s == 0.1 and len(flux.sent) == 3


# --- through the API (simulated model, paced) -----------------------------------------------


def _events(text: str) -> list[dict]:
    return [json.loads(x[5:]) for x in text.splitlines() if x.startswith("data:")]


def _start(client) -> str:  # noqa: F811
    with client.stream(
        "POST",
        "/generation/fil",
        json={"fil_mode": "expose", "statement": "Un réservoir conique se remplit."},
    ) as res:
        assert res.status_code == 200
        events = _events("".join(res.iter_text()))
    assert events[-1]["status"] == "valide", events[-1]
    return events[0]["id"]


def _lines(res) -> list[dict]:
    return [json.loads(x) for x in "".join(res.iter_text()).splitlines() if x.strip()]


@pytest.fixture
def paced(monkeypatch):
    import app.routes.generation as gen
    from app.config import get_settings

    get_settings.cache_clear()
    llm = SimulatedLLM(ttft_s=0.05, tokens_per_s=4000)
    monkeypatch.setattr(gen, "get_llm", lambda *a, **k: llm)
    yield llm
    get_settings.cache_clear()


def test_the_next_step_comes_beat_by_beat_then_whole_with_the_same_beats(client, paced) -> None:  # noqa: F811
    with client:
        sid = _start(client)
        with client.stream(
            "POST", f"/generation/fil/{sid}/suite/flux", json={"after": "s1"}
        ) as res:
            assert res.status_code == 200
            lines = _lines(res)
    temps = [x for x in lines if x["type"] == "temps"]
    final = lines[-1]
    assert final["type"] == "step", final
    assert temps, lines  # at least one beat before the whole step
    whole = final["step"]["beats"]
    counts = [len(t["step"]["beats"]) for t in temps]
    assert counts == sorted(counts) and counts[-1] <= len(whole)
    for t in temps:  # each one a prefix of the whole step (never written again)
        assert t["step"]["id"] == final["step"]["id"]
        assert t["step"]["beats"] == whole[: len(t["step"]["beats"])]
        assert t["after"] == "s1"


def test_the_beats_say_their_voice_at_once(client, paced) -> None:  # noqa: F811
    import app.routes.generation as gen

    with client:
        sid = _start(client)
        with client.stream(
            "POST", f"/generation/fil/{sid}/suite/flux", json={"after": "s1"}
        ) as res:
            lines = _lines(res)
        voice = gen._VOICE[sid]
        step = lines[-1]["step"]["id"]
        assert step in voice.alone  # said beat by beat, never by groups
        assert step in voice.tasks


def test_without_it_each_step_comes_whole(client, paced, monkeypatch) -> None:  # noqa: F811
    from app.config import get_settings

    monkeypatch.setenv("TEMPS_EN_FLUX", "false")
    get_settings.cache_clear()
    with client:
        sid = _start(client)
        with client.stream(
            "POST", f"/generation/fil/{sid}/suite/flux", json={"after": "s1"}
        ) as res:
            lines = _lines(res)
    assert [x["type"] for x in lines] == ["step"]


def test_the_plain_suite_is_unchanged(client, paced) -> None:  # noqa: F811
    with client:
        sid = _start(client)
        res = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
        assert res.status_code == 200 and res.json()["type"] == "step"
        # asked again in a stream once written: the whole step only
        with client.stream(
            "POST", f"/generation/fil/{sid}/suite/flux", json={"after": "s1"}
        ) as again:
            lines = _lines(again)
    assert [x["type"] for x in lines] == ["step"]


def test_an_unknown_step_is_told_as_a_line(client, paced) -> None:  # noqa: F811
    with client:
        sid = _start(client)
        with client.stream(
            "POST", f"/generation/fil/{sid}/suite/flux", json={"after": "s9"}
        ) as res:
            lines = _lines(res)
    assert lines[-1]["type"] == "error" and lines[-1]["status"] == 422


def test_a_mini_step_comes_beat_by_beat_too(client, paced) -> None:  # noqa: F811
    with client:
        sid = _start(client)
        res = client.post(f"/generation/fil/{sid}/autrement", json={"after": "s1", "beat": 0})
        assert res.status_code == 200, res.text
        with client.stream("GET", f"/generation/fil/{sid}/intervention/etape/flux") as got:
            assert got.status_code == 200
            lines = _lines(got)
    final = lines[-1]
    assert final["type"] == "step", final
    temps = [x for x in lines if x["type"] == "temps"]
    assert temps, lines
    for t in temps:
        assert t["step"]["beats"] == final["step"]["beats"][: len(t["step"]["beats"])]
        assert "plan" in t and t["after"] == "s1"


def test_a_next_step_asked_while_the_one_before_is_written_waits_for_it() -> None:
    import asyncio

    from app.generation.fil import FilGenerator, FilSession, Written
    from app.generation.prompts import LessonRequest

    async def scenario() -> bool:
        session = FilSession(LessonRequest("x", "notion"))
        generator = FilGenerator.__new__(FilGenerator)
        session.steps = [type("S", (), {"id": "s1"})()]  # type: ignore[list-item]
        done = asyncio.Event()

        async def writing() -> None:
            await asyncio.sleep(0.05)
            done.set()

        # s2 is still written (beat by beat) when the browser asks for the step after it
        session.written["s1"] = Written((), asyncio.create_task(writing()))
        await FilGenerator._settle(generator, session, "s2")
        return done.is_set()

    assert asyncio.run(scenario())


# --- the voice woken before a decision ------------------------------------------------------


def test_the_voice_is_woken_by_a_bare_head_at_most_every_20_s() -> None:
    import asyncio

    from app.providers.limits import CallLimiter
    from app.providers.tts import LimitedTTS

    class Client:
        def __init__(self) -> None:
            self.heads: list[str] = []

        async def head(self, url: str):
            self.heads.append(url)

    class Remote:
        name = "distant"
        base_url = "https://voix.exemple"

        def __init__(self) -> None:
            self.client = Client()

    inner = Remote()
    tts = LimitedTTS(inner, CallLimiter.__new__(CallLimiter))  # type: ignore[arg-type]

    async def twice() -> tuple[bool, bool]:
        return await tts.wake(), await tts.wake()

    assert asyncio.run(twice()) == (True, False)
    assert inner.client.heads == ["https://voix.exemple"]  # no key, no synthesis

    class Local:
        name = "local"

    assert asyncio.run(LimitedTTS(Local(), None).wake()) is False  # type: ignore[arg-type]


def test_an_intervention_wakes_the_voice(client, paced, monkeypatch) -> None:  # noqa: F811
    from app.voice.lesson import LessonVoice

    woken: list[bool] = []
    monkeypatch.setattr(LessonVoice, "wake", lambda self: woken.append(True))
    with client:
        sid = _start(client)
        res = client.post(f"/generation/fil/{sid}/voix/reveil")
        assert res.status_code == 204
        with client.stream(
            "POST",
            f"/generation/fil/{sid}/intervention/flux",
            json={"after": "s1", "text": "pourquoi ?"},
        ) as got:
            _lines(got)
    assert len(woken) == 2


# --- the acknowledgements and the measures --------------------------------------------------


def test_every_tutor_has_its_three_acknowledgements() -> None:
    from app.voice.tutors import get_tutors

    for tutor in get_tutors().tutors.values():
        assert tutor.phrase("accuse_question.0") == "Bonne question."
        assert tutor.phrase("accuse_demande.0") == "D'accord."
        assert tutor.phrase("accuse_incompris.0") == "Pas de souci, je reprends autrement."


def test_the_fluidity_summary_gives_p50_p95_and_the_targets() -> None:
    from app.generation.fluidite import summary

    report = {
        "attentes": [
            {"kind": "etape", "ms": 0},
            {"kind": "etape", "ms": 400},
            {"kind": "temps", "ms": 1200},
        ],
        "gels": 1,
        "pire_gel_ms": 250,
    }
    interventions = [
        {"temps": {"premiere_phrase": 2600, "accuse": 1240}},
        {"temps": {"premiere_phrase": 900}},
        {"tour": 3},  # a typed one: no times
    ]
    out = summary(report, interventions)
    assert out["etape"] == {"n": 2, "p50_ms": 0.0, "p95_ms": 400.0}
    assert out["reaction"]["p95_ms"] == 1240.0 and out["premier_mot"]["p95_ms"] == 2600.0
    assert out["temps"]["plus_d_1_s"] == 1 and out["gels"] == 1
    assert out["cibles"] == {
        "reaction_p95_sous_1_5_s": True,
        "premier_mot_p95_sous_3_s": True,
        "aucun_temps_mort_de_plus_d_1_s": False,
    }


def test_the_browser_report_is_kept_and_given_by_cout(client, paced) -> None:  # noqa: F811
    with client:
        sid = _start(client)
        body = {"attentes": [{"kind": "etape", "ms": 300}], "gels": 0, "pire_gel_ms": 0}
        assert client.post(f"/generation/fil/{sid}/fluidite", json=body).status_code == 204
        client.post(
            f"/generation/fil/{sid}/intervention/temps", json={"accuse": 1210, "texte_final": 5}
        )
        cout = client.get(f"/generation/fil/{sid}/cout").json()
    assert cout["fluidite"]["etape"]["p95_ms"] == 300.0


def test_the_simulated_bench_before_and_after() -> None:
    from app.generation.banc_fluidite import percentile, report, run

    out = run(trials=2, seed=3)
    print("\n" + report(out))
    before, after = out["avant"], out["apres"]
    assert before.first_word and after.first_word and after.reaction
    # the first word of a step written while the student waits: sooner, beat by beat
    assert percentile(after.first_word, 50) < percentile(before.first_word, 50)
    # the first reaction (the acknowledgement) under 1.5 s
    assert percentile(after.reaction, 95) < 1.5
    assert after.answer_word  # its p95 is reported (the target, 3 s, is read in a real lesson)
    assert all(gap <= 1.0 for gap in after.beat_gaps)
