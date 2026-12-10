"""S11g2: the beats of step 1 said as they come, the spoken start on the board (« Au
programme » written by the player), the start measured."""

import json
from pathlib import Path

import pytest

from app.generation.extract import StreamSplitter


def _events(text: str) -> list[dict]:
    return [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app
    from app.routes import generation

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    generation._CACHES.clear()
    try:
        yield TestClient(app)
    finally:
        get_settings.cache_clear()
        generation._CACHES.clear()


# --- 2. the voice of step 1, beat by beat ---------------------------------------------------


def test_the_splitter_gives_each_beat_before_its_step() -> None:
    text = json.dumps(
        {
            "header": {"title": "T"},
            "steps": [
                {
                    "id": "s1",
                    "title": "x",
                    "beats": [{"say": "Un {", "do": [{"op": "a"}]}, {"say": "Deux"}],
                    "question": {"solution": [{"say": "pas un temps"}]},
                }
            ],
        }
    )
    splitter = StreamSplitter(beats=True)
    parts = [p for i in range(0, len(text), 7) for p in splitter.feed(text[i : i + 7])]
    kinds = [k for k, _ in parts]
    assert kinds == ["header", "beat", "beat", "step"]
    assert [v["say"] for k, v in parts if k == "beat"] == ["Un {", "Deux"]
    # without the option: as before
    assert [k for k, _ in StreamSplitter().feed(text)] == ["header", "step"]


def test_the_beats_of_step_1_are_said_before_the_step_and_once(client) -> None:
    from app.routes import generation

    said: list[str] = []
    real = generation.LessonVoice.warm

    def counted(self, say: str, *more) -> None:  # C4: and its priority
        said.append(say)
        real(self, say, *more)

    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(generation.LessonVoice, "warm", counted)
        body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif"}
        with client.stream("POST", "/generation/fil", json=body) as res:
            events = _events("".join(res.iter_text()))
    step = next(e for e in events if e["type"] == "step")["step"]
    assert said and said == [b["say"] for b in step["beats"]][: len(said)]
    lesson = events[0]["id"]
    voice = client.get(f"/generation/fil/{lesson}/voix/{step['id']}").json()
    assert voice["type"] == "voice" and all(b is not None for b in voice["beats"] if b)
    # each text synthesized once (the step found its beats in the cache)
    from app.voice.speech import spoken_text

    records = generation._VOICE[lesson].journal.records
    mine = [r for r in records if r.phrase in ("_etape1", step["id"])]
    solution = (step.get("question") or {}).get("solution") or []
    texts = {spoken_text(b["say"]) for b in step["beats"] + solution} - {""}
    assert any(r.phrase == "_etape1" for r in mine)
    assert len(mine) == len(texts)


# --- 3. the start on the board ----------------------------------------------------------------


def test_the_player_gets_the_texts_of_the_start(client) -> None:
    from app.voice.tutors import start_texts

    body = {
        "statement": "Un réservoir conique se remplit.",
        "fil_mode": "interactif",
        "prenom": "Ana",
    }
    with client.stream("POST", "/generation/fil", json=body) as res:
        events = _events("".join(res.iter_text()))
    assert events[0]["hello"] == "Bonjour Ana !"
    header = next(e for e in events if e["type"] == "header")
    titles = [p["title"] for p in header["header"]["plan"]]
    assert header["start"] == start_texts(header["header"]["title"], titles)
    plan = client.get(f"/generation/fil/{events[0]['id']}/voix/_plan").json()
    assert plan["texts"] == header["start"]
    state = client.get(f"/generation/fil/{events[0]['id']}").json()
    assert state["hello"] == "Bonjour Ana !" and state["start"] == header["start"]


def test_start_texts() -> None:
    from app.voice.tutors import start_texts

    assert start_texts("Le réservoir conique", ["Le problème", "Volume", "Conclusion"]) == [
        "Aujourd'hui, on voit le réservoir conique.",
        "On va voir trois choses : le problème, volume et conclusion.",
    ]
    assert start_texts("Dérivée", ["QCM final"]) == [
        "Aujourd'hui, on voit dérivée.",
        "Au programme : QCM final.",
    ]


def _opening(header: dict, steps: list[dict], hello: str = "Bonjour !") -> dict:
    """What the player prepares (web/src/lib/lesson/opening.ts)."""
    items = [p["title"] for p in header["plan"]][:8]
    accueil = {"id": "accueil", "kind": "explain", "beats": [{"say": hello, "do": []}]}
    prog = {
        "id": "programme",
        "kind": "explain",
        "beats": [
            {
                "say": "Aujourd'hui, on voit le réservoir.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "text",
                            "id": "g_titre",
                            "text": header["title"],
                            "bold": True,
                            "size": "l",
                        },
                    }
                ],
            },
            {
                "say": "Au programme. D'abord, le problème.",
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
    lead = [
        {"id": "accueil", "title": "Accueil", "kind": "explain", "dur": 2},
        {"id": "programme", "title": "Programme", "kind": "explain", "dur": 10},
    ]
    return {
        "header": {**header, "plan": lead + header["plan"]},
        "steps": [accueil, prog, *steps],
        "fil": {"sans_solution": []},
    }


def test_the_opening_steps_are_prepared(client) -> None:

    raw = json.loads(
        (Path(__file__).parents[1] / "app/scenario/exemples/reservoir.json").read_text(
            encoding="utf-8"
        )
    )
    res = client.post(
        "/scenario/preparer?partiel=1", json=_opening(raw["header"], raw["steps"][:1])
    )
    assert res.status_code == 200, res.text[:500]
    body = res.json()
    assert [s["id"] for s in body["scenario"]["steps"]][:3] == ["accueil", "programme", "s1"]
    assert "g_prog" in body["layout"]["els"]
    # before the header: the greeting alone, under a provisional header
    early = {
        "header": {
            "version": 1,
            "lang": "fr",
            "layout": "cahier",
            "title": "Leçon",
            "mode": "exercise",
            "plan": [{"id": "accueil", "title": "Accueil", "kind": "explain", "dur": 2}],
        },
        "steps": [{"id": "accueil", "kind": "explain", "beats": [{"say": "Bonjour !", "do": []}]}],
        "fil": {"sans_solution": []},
    }
    assert client.post("/scenario/preparer?partiel=1", json=early).status_code == 200


# --- 4. the start measured --------------------------------------------------------------------


def test_the_silence_before_step_1() -> None:
    from app.generation.fil_compare import start_silence

    # step 1 ready before the end of the spoken start: no silence
    assert start_silence(header_s=1.0, step1_s=8.0, hello_s=1.5, plan_s=10.0) == 0.0
    # the header late: a silence after « Bonjour », none after the programme
    assert start_silence(header_s=6.0, step1_s=10.0, hello_s=1.5, plan_s=10.0) == 4.5
    # step 1 late: the silence after the programme
    assert start_silence(header_s=1.0, step1_s=20.0, hello_s=1.5, plan_s=10.0) == 8.5


async def test_the_start_is_measured_with_realistic_latencies() -> None:
    """Simulated (scaled ×1/50): first token 2 s, 80 tokens/s, synthesis 1.2 s a text."""
    from app.generation.fil import FilGenerator, FilSession
    from app.generation.fil_compare import play_lesson
    from app.generation.prompts import LessonRequest
    from app.providers.simulated import SimulatedLLM
    from tests.test_generation import HAIKU, limited

    scale = 50
    sim = limited(SimulatedLLM(ttft_s=2.0 / scale, tokens_per_s=80 * scale))
    gen = FilGenerator(HAIKU, llm_for=lambda _spec: sim)
    session = FilSession(LessonRequest("Un réservoir conique se remplit."), "interactif")
    f = await play_lesson(gen, session)
    header, step1 = f.header_s * scale, f.step1_s * scale
    assert 0 < header < step1
    assert f.start_said_s > 5  # « Bonjour », « Aujourd'hui… », « Au programme… »
    assert f.silence_s >= 0
