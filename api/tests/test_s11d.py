"""S11d: the four tutors, the spoken start, the length by difficulty, fewer repairs.

All simulated (FakeTTS, simulated or scripted models): no paid call.
"""

import argparse
import asyncio
import copy
import json
from pathlib import Path

import pytest

from app.config import Settings
from app.generation.fil import FilGenerator
from app.generation.fil_compare import _aimed
from app.generation.prompts import LessonRequest, system_prompt
from app.providers.anthropic_llm import AnthropicLLM
from app.providers.limits import CallLimiter
from app.providers.llm import LLMMessage, LLMRequest
from app.providers.registry import get_registry
from app.providers.tts import FakeTTS, LimitedTTS, TTSRequest
from app.providers.voices import get_voices
from app.scenario.marks import live_piece, whole_piece
from app.scenario.models import Header
from app.scenario.pace import pace_warnings, target
from app.scenario.validate import validate_scenario
from app.voice import tutors as tut
from app.voice.cli import relances
from app.voice.lesson import LessonVoice, MemoryTtsJournal, VoiceCache
from app.voice.tutors import get_tutors

SETTINGS = Settings(_env_file=None)
VOICES = get_voices(SETTINGS)
TUTORS = tut.load(voices=set(VOICES))
EXAMPLES = Path(__file__).parents[1] / "app" / "scenario" / "exemples"


# --- 1. the registry --------------------------------------------------------------------------


def test_the_registry_has_the_four_tutors() -> None:
    names = {t.id: t.name for t in TUTORS.tutors.values()}
    assert names == {"lea": "Léa", "hugo": "Hugo", "ines": "Inès", "samuel": "Samuel"}
    genders = sorted(t.gender for t in TUTORS.tutors.values())
    assert genders == ["femme", "femme", "homme", "homme"]
    used = [t.voice for t in TUTORS.tutors.values()]
    # 15/12: Hugo and Samuel speak with Inworld 1.5 Mini, Léa and Inès keep Speechify
    assert len(set(used)) == 4 and {VOICES[v].provider for v in used} == {"speechify", "inworld"}
    assert TUTORS.default == "samuel" and TUTORS.get(None).id == "samuel"
    for t in TUTORS.tutors.values():
        relances = sum(len(v) for v in t.relances.values())
        assert (
            25 <= relances <= 140  # V2: + 9 « fait_* » (3 each); X1, X1c: + 6; Q7: + 12
        ), (  # S13r: + small talk; R19: + order confirmations (cached once)
            t.id,
            relances,
        )  # S13: + 3 « tableau », S13b: + 3 « autrement », S13d: + 3 « question »
        # S13j: + 4 « ecoute »
        # F1: the acknowledgements are one fixed phrase each (never said twice in a row)
        assert all(len(t.relances[s]) >= 3 for s in tut.SITUATIONS if not s.startswith("accuse_"))
        assert t.presentation.startswith(("Salut", "Bonjour")) and t.name in t.presentation


def _raw() -> dict:
    import tomllib

    return tomllib.loads(tut.DEFAULT_FILE.read_text(encoding="utf-8"))


def test_a_broken_registry_is_refused() -> None:
    raw = _raw()
    del raw["tuteur"]["lea"]["relances"]["indice"]
    with pytest.raises(ValueError, match="no relance for indice"):
        tut.parse(raw)
    raw = _raw()
    raw["tuteur"]["hugo"]["voix"] = "inconnue"
    with pytest.raises(ValueError, match="not in voix.toml"):
        tut.parse(raw, set(VOICES))
    with pytest.raises(ValueError, match="default tutor"):
        tut.parse(_raw(), default="personne")
    assert tut.parse(_raw(), default="lea").default == "lea"


def test_phrases_by_key_and_variants_never_repeated() -> None:
    lea = TUTORS.tutors["lea"]
    assert lea.phrase("apercu") == lea.presentation and lea.phrase("reste")
    assert lea.phrase("bonne.0") == lea.relances["bonne"][0]
    assert lea.phrase("bonne.99") is None and lea.phrase("inconnu.0") is None
    assert len(lea.keys()) == 2 + sum(len(v) for v in lea.relances.values())
    last = None
    import random

    rng = random.Random(3)
    for _ in range(50):
        got = tut.pick(4, last, rng)
        assert got != last
        last = got
    assert tut.pick(1, 0) == 0


# --- 2. the tone: the common prompt stays the same bytes --------------------------------------


class RecordingLLM:
    name = "fake"

    def __init__(self, reply: str) -> None:
        self.reply = reply
        self.requests: list[LLMRequest] = []

    async def complete(self, request):
        from app.providers.llm import LLMResponse

        self.requests.append(request)
        return LLMResponse(self.reply, request.model or "")

    async def stream(self, request):
        self.requests.append(request)
        yield self.reply


def test_the_common_prompt_is_the_same_for_the_four_tutors() -> None:
    spec = get_registry(SETTINGS).get("haiku")
    systems, extras = set(), set()
    for t in TUTORS.tutors.values():
        g = FilGenerator(spec, system=system_prompt(), tone=t.tone())
        req = g._request(spec, [LLMMessage("user", "x")])
        systems.add(req.system)
        extras.add(req.system_extra)
        assert t.character.strip() in req.system_extra and req.system_extra not in req.system
        assert req.full_system.startswith(req.system.rstrip("\n"))
    assert systems == {system_prompt()} and len(extras) == 4
    # Anthropic: the common part and the tone are two blocks, each with its cache point
    params = AnthropicLLM("k").params(
        LLMRequest([LLMMessage("user", "x")], system="COMMON", system_extra="TONE", model="m")
    )
    assert params["system"] == [
        {"type": "text", "text": "COMMON", "cache_control": {"type": "ephemeral"}},
        {"type": "text", "text": "TONE", "cache_control": {"type": "ephemeral"}},
    ]
    alone = AnthropicLLM("k").params(LLMRequest([LLMMessage("user", "x")], system="C", model="m"))
    assert len(alone["system"]) == 1


def test_the_tone_never_changes_the_structure() -> None:
    for t in TUTORS.tutors.values():
        tone = t.tone()
        assert tone.startswith(tut.TONE_HEAD)
        assert "jamais la structure de la leçon, le tableau, le format ni les calculs" in tone
        assert len(tone) < 900  # a few lines (S14d: with the method)


# --- 3. preview and relances through the cache ------------------------------------------------


def limited(inner) -> LimitedTTS:
    s = Settings(_env_file=None, provider_backoff_base_s=0.001, provider_backoff_max_s=0.001)
    return LimitedTTS(inner, CallLimiter.from_settings("tts", s))


class CountingTTS(FakeTTS):
    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []

    async def synthesize(self, request: TTSRequest):
        self.calls.append(request.text)
        return await super().synthesize(request)


async def test_relances_are_said_once_into_the_cache(tmp_path: Path) -> None:
    inner = CountingTTS()
    args = argparse.Namespace(tuteur="lea", budget=0.10, sortie=tmp_path, simule=True)
    assert await relances(args, tts_for=lambda spec: limited(inner)) == 0
    lea = TUTORS.tutors["lea"]
    # R32: said as the routes say them (`spoken_text`), so that `?cache=seul` finds them
    from app.routes.voix import HELLO_BARE, HELLO_FIXED
    from app.voice.speech import spoken_text

    # SV3: the fixed parts of the greeting of the loading screen too
    said = {spoken_text(lea.phrase(k)) for k in lea.keys()} | {HELLO_FIXED, HELLO_BARE}
    assert sorted(inner.calls) == sorted(said)
    first = len(inner.calls)
    assert await relances(args, tts_for=lambda spec: limited(inner)) == 0
    assert len(inner.calls) == first  # all in the cache: no call


async def test_relances_stop_at_the_budget(tmp_path: Path) -> None:
    inner = CountingTTS()
    args = argparse.Namespace(tuteur="", budget=0.01, sortie=tmp_path, simule=True)
    assert await relances(args, tts_for=lambda spec: limited(inner)) == 3
    assert 0 < len(inner.calls) < 40  # stopped during the first tutor (31 phrases)


# --- routes: start, preview, change of tutor -------------------------------------------------


def _start(client, statement: str = "Un réservoir conique se remplit.", **extra) -> list[dict]:
    body = {"statement": statement, "fil_mode": "interactif", **extra}
    with client.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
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


def test_the_tutor_cards_and_the_preview(client, tmp_path: Path) -> None:
    got = client.get("/voix/tuteurs").json()
    assert got["default"] == "samuel" and [t["id"] for t in got["tutors"]] == [
        "lea",
        "hugo",
        "ines",
        "samuel",
    ]
    assert "caractere" not in json.dumps(got) and got["tutors"][0]["relances"]["bonne"] == 4
    first = client.get("/voix/tuteurs/lea/dire/apercu").json()
    assert first["text"].startswith("Salut, moi c'est Léa") and first["url"]
    files = sorted(p.name for p in tmp_path.iterdir())
    again = client.get("/voix/tuteurs/lea/dire/apercu").json()
    assert again["url"] == first["url"] and sorted(p.name for p in tmp_path.iterdir()) == files
    assert (
        client.get("/voix/tuteurs/hugo/dire/bonne.1").json()["text"]
        == "Bingo, en plein dans le mille !"
    )
    assert client.get("/voix/tuteurs/hugo/dire/bonne.9").status_code == 404
    assert client.get("/voix/tuteurs/personne/dire/apercu").status_code == 404


def test_the_spoken_start(client) -> None:
    events = _start(client, tuteur="lea")
    hello = events[0]
    assert hello["tutor"]["id"] == "lea" and hello["voice"]["name"] == "speechify-lea"
    sid = hello["id"]
    start = client.get(f"/generation/fil/{sid}/voix/_debut").json()
    # S11g2: no statement read (step 1 explains it on the board); S13s: « Bonjour ! » alone,
    # the hook on the subject (or one generic sentence) is asked by the browser if needed
    assert start["type"] == "voice" and len(start["beats"]) == 1 and all(start["beats"])
    assert start["texts"] == ["Bonjour !"] and hello["wait"] == ""
    plan = client.get(f"/generation/fil/{sid}/voix/_plan").json()
    # S11g2: « Aujourd'hui, on voit … » then « Au programme … »
    assert plan["type"] == "voice" and len(plan["beats"]) == 2
    assert plan["texts"][0].startswith("Aujourd'hui, on voit ")
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    assert cost["voice_calls"] >= 3  # the start is counted in the lesson


def test_a_long_statement_is_not_read(client) -> None:
    long = "Un réservoir conique se remplit d'eau. " + "On donne une donnée de plus. " * 20
    sid = _start(client, statement=long, tuteur="ines")[0]["id"]
    start = client.get(f"/generation/fil/{sid}/voix/_debut").json()
    # S11g2: not read; S13s: « Bonjour ! » alone, nothing of the statement
    assert len(start["beats"]) == 1
    assert not any("réservoir" in t for t in start["texts"])


def test_the_tutor_changes_during_the_lesson(client) -> None:
    from app.routes import generation

    sid = _start(client)[0]["id"]
    before = client.get(f"/generation/fil/{sid}/voix/s1").json()
    out = client.post(f"/generation/fil/{sid}/tuteur", json={"tuteur": "hugo"}).json()
    assert out["tutor"]["name"] == "Hugo" and out["voice"] == "inworld15-mini-mathieu"
    after = client.get(f"/generation/fil/{sid}/voix/s1").json()
    # said again with the new voice (other files), the texts unchanged
    assert [b["url"] for b in after["beats"]] != [b["url"] for b in before["beats"]]
    assert len(after["beats"]) == len(before["beats"])
    assert "Hugo" in generation._FIL[sid][1].tone  # the tone of the next steps
    bad = client.post(f"/generation/fil/{sid}/tuteur", json={"tuteur": "personne"})
    assert bad.status_code == 422


async def test_switch_says_again_only_what_was_said(tmp_path: Path) -> None:
    inner = CountingTTS()
    v = LessonVoice(
        VOICES["speechify-romain"], limited(inner), VoiceCache(tmp_path), MemoryTtsJournal()
    )
    v.prepare({"id": "s1", "beats": [{"say": "Une phrase."}, {"say": "Une autre."}]})
    await v.drain()
    v.switch(VOICES["speechify-romain"])  # same voice: nothing
    await v.drain()
    assert len(inner.calls) == 2
    v.switch(VOICES["speechify-isabelle"])
    got = await v.step_voice("s1")
    assert len(inner.calls) == 4 and len(got["beats"]) == 2


async def test_the_plan_waits_for_the_header(tmp_path: Path) -> None:
    v = LessonVoice(VOICES["speechify-romain"], limited(CountingTTS()), VoiceCache(tmp_path))
    waiting = asyncio.create_task(v.step_voice("_plan"))
    await asyncio.sleep(0.01)
    assert not waiting.done()
    v.announce(tut.plan_text(["Le problème", "L'eau monte", "Conclusion"]))
    got = await waiting
    assert got is not None and len(got["beats"]) == 1


def test_the_texts_of_the_start() -> None:
    ines = TUTORS.tutors["ines"]
    assert tut.statement_texts("  Résoudre  2x + 3 = 7. ", ines) == ["Résoudre 2x + 3 = 7."]
    long = "Première phrase ici. " + "x" * 450
    assert tut.statement_texts(long, ines) == ["Première phrase ici.", ines.rest]
    assert tut.plan_text(["Le problème", "Relier r et h", "Volume", "Conclusion"]) == (
        "On va voir quatre choses : le problème, relier r et h, volume et conclusion."
    )
    assert tut.plan_text(["QCM final"]) == "Au programme : QCM final."
    assert tut.plan_text([]) == ""


# --- 4. length by difficulty --------------------------------------------------------------------


def _header(length: str | None, steps: int = 5) -> Header:
    plan = [{"id": f"s{i}", "title": "T", "kind": "explain", "dur": 30} for i in range(steps)]
    raw = {"version": 1, "lang": "fr", "title": "T", "mode": "exercise", "plan": plan}
    if length:
        raw["length"] = length
    return Header.model_validate(raw)


def test_the_target_comes_from_the_plan() -> None:
    assert target(_header("court")) == (1.5, 3.0)
    assert target(_header("moyen")) == (3.0, 4.0)
    assert target(_header("long")) == (4.0, 6.0)
    assert target(_header(None)) == (4.0, 6.0)  # the mode, as before
    assert _aimed(_header("court")) == "court 1.5-3" and _aimed(None) == ""
    # a short lesson of 2.5 min plan is fine for `court`, too short without a length
    assert not any("plan of" in w for w in pace_warnings(_header("court"), []))
    assert any("plan of" in w for w in pace_warnings(_header(None), []))


def test_the_prompt_examples_give_their_length() -> None:
    for name, length in (("reservoir", "moyen"), ("probas-cahier", "court")):
        raw = json.loads((EXAMPLES / f"{name}.json").read_text(encoding="utf-8"))
        assert raw["header"]["length"] == length


def test_a_header_without_length_is_still_valid() -> None:
    assert _header(None).length is None


def test_the_start_message_says_how_to_choose() -> None:
    from app.generation.prompts import fil_start_message, plan_need

    msg = fil_start_message(LessonRequest("Un énoncé."), "interactif")
    assert "`length` selon la difficulté" in msg
    assert plan_need(_header("court")) == 4 and plan_need(_header(None)) == 7
    assert "`length`" in system_prompt() and "250 à 490 mots" in system_prompt()


def test_a_step_of_2_beats_is_a_warning() -> None:
    header = _header("court", 4)
    from app.scenario.models import Step

    step = Step.model_validate(
        {"id": "s1", "kind": "explain", "beats": [{"say": "Un.", "do": []}] * 2}
    )
    assert any("fewer than 3" in w for w in pace_warnings(header, [step]))
    # Q3: the first step may have 2 beats (the prompt says « l'étape 1 : 2 à 4 »)
    first = step.model_copy(update={"id": "s0"})
    assert not any("fewer than 3" in w for w in pace_warnings(header, [first]))


# --- 5. fewer repairs ---------------------------------------------------------------------------


def _with_frame(lines: list[tuple[float, float, float, float]]) -> dict:
    raw = json.loads((EXAMPLES / "reservoir.json").read_text(encoding="utf-8"))
    beat = raw["steps"][-1]["beats"][-1]
    beat["do"].append({"do": "draw", "el": {"type": "figure", "id": "circ", "w": 560, "h": 340}})
    for i, (x1, y1, x2, y2) in enumerate(lines):
        el = {"type": "line", "id": f"w_{i}", "in": "circ", "x1": x1, "y1": y1, "x2": x2, "y2": y2}
        beat["do"].append({"do": "draw", "el": {**el, "color": "#34495E"}})
    return raw


def _overlaps(raw: dict) -> list:
    report = validate_scenario(copy.deepcopy(raw), fix=False)
    return [
        e
        for e in report.errors
        if e.type == "overlap" and set(e.ids) <= {f"w_{i}" for i in range(4)}
    ]


def test_the_sides_of_a_frame_meeting_at_corners_do_not_overlap() -> None:
    frame = [(120, 80, 460, 80), (460, 80, 460, 260), (460, 260, 120, 260), (120, 260, 120, 80)]
    assert _overlaps(_with_frame(frame)) == []


def test_lines_lying_on_each_other_still_overlap() -> None:
    same_way = [(120, 80, 460, 80), (120, 80, 300, 80)]  # from the same end, the same way
    assert _overlaps(_with_frame(same_way))


def test_a_piece_cutting_a_formula_is_widened() -> None:
    texts = ["On résout $2x + 3 = 7$ pour trouver x."]
    assert whole_piece(texts, "2x + 3 = 7", 1) == "$2x + 3 = 7$"
    assert whole_piece(texts, "pour trouver", 1) is None  # cuts nothing


def test_a_piece_with_a_live_value_written_otherwise_is_found() -> None:
    texts = ["La hauteur monte de {{dhdt:1}} m/min environ."]
    assert live_piece(texts, "{{dhdt:2}} m/min") == "{{dhdt:1}} m/min"
    assert live_piece(texts, "{{dh:2}} m/min") is None  # another name
    assert live_piece(texts, "monte de") is None  # no live value: not this fix


def test_the_check_fixes_such_pieces() -> None:
    from app.scenario.check import validate_scenario as check

    raw = json.loads((EXAMPLES / "reservoir.json").read_text(encoding="utf-8"))
    beat = raw["steps"][-1]["beats"][-1]
    beat["do"].append(
        {
            "do": "draw",
            "el": {
                "type": "text",
                "id": "t_val9",
                "text": "Ici {{dhdt:2}} m/min, puis $2x + 3 = 7$.",
            },
        }
    )
    beat["do"].append({"do": "underline", "id": "t_val9", "text": "{{dhdt:1}} m/min"})
    beat["do"].append({"do": "circle", "id": "t_val9", "text": "2x + 3"})
    fixes: list = []
    check(raw, fixes=fixes)
    said = " ".join(str(f) for f in fixes)
    assert "read '{{dhdt:2}} m/min'" in said and "read '$2x + 3 = 7$'" in said


def test_the_wait_sentence_of_each_tutor() -> None:
    """S11h: 3 or 4 variants per tutor, no first name, picked at random, pre-generated."""
    import random

    from app.voice.tutors import wait_text

    for tutor in get_tutors().tutors.values():
        variants = tutor.relances["accueil"]
        assert 3 <= len(variants) <= 4
        assert all("{" not in v and "prénom" not in v for v in variants)
        assert wait_text(tutor, random.Random(1)) in variants
        assert "accueil.0" in tutor.keys()  # `cli voix relances` says them in advance
