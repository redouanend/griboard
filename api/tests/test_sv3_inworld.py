"""SV3: the tutors' voices on Inworld (series « tuteurs-inworld »), switch by configuration.

Voices of the series (TTS-1.5 Mini and TTS-2 Flash), `cli voix ecoute --serie tuteurs-inworld`
in simulated mode, a set of tutor voices (`voix_inworld`, VOIX_TUTEURS=inworld), the backup
chain Inworld → Pocket with Speechify cut (VOIX_FOURNISSEURS_COUPES), word timings and cost of
an Inworld voice, and `cli voix relances --jeu inworld`. No network, no real call.
"""

import argparse
import asyncio
import json
from pathlib import Path

import httpx2 as httpx
import pytest

from app.config import Settings
from app.providers import voices as voices_module
from app.providers.errors import ProviderCreditError, ProviderHTTPError
from app.providers.inworld_tts import InworldTTS
from app.providers.tts import FakeTTS, TTSRequest, reset_credit
from app.providers.voices import backup_voices, cut_providers, get_voices, load
from app.routes import generation
from app.scenario.cli import main as cli_main
from app.voice import cli as voice_cli
from app.voice import samples
from app.voice.lesson import LessonVoice, MemoryTtsJournal, VoiceCache, fingerprint
from app.voice.speech import spoken_text
from app.voice.tutors import get_tutors
from app.voice.tutors import load as load_tutors
from tests.test_voices import B64_MP3, body_of, limited, transport

VOICES = load()
TEXT = "Donc dh sur dt vaut zéro virgule cinq sur pi."


@pytest.fixture(autouse=True)
def _no_credit_memory():
    reset_credit()
    yield
    reset_credit()


def settings(**kw) -> Settings:
    return Settings(_env_file=None, **kw)


# --- 1. the voices of the series -----------------------------------------------------------


def test_each_voice_of_the_series_on_15_mini_and_tts2_flash() -> None:
    names = samples.TUTEURS_INWORLD_VOICES
    assert len(names) == 16 and all(n in VOICES for n in names)
    models = {VOICES[n].model for n in names}
    assert models == {"inworld-tts-1.5-mini", "inworld-tts-2-flash"}
    for who in samples.TUTEURS_INWORLD_PEOPLE:
        mini, flash = VOICES[f"inworld15-mini-{who}"], VOICES[f"inworld2-flash-{who}"]
        assert mini.voice == flash.voice and mini.provider == flash.provider == "inworld"
        assert mini.model == "inworld-tts-1.5-mini" and flash.model == "inworld-tts-2-flash"
        for spec in (mini, flash):
            assert spec.per_million_chars == 15.0 and spec.word_timings
    # 4 men and 4 women, Alain and Hélène (marked low on 02/12) left out
    timbres = [VOICES[f"inworld2-flash-{w}"].timbre for w in samples.TUTEURS_INWORLD_PEOPLE]
    assert timbres.count("grave") == 4 and timbres.count("aigue") == 4
    assert not {"Alain", "Hélène"} & {VOICES[n].voice for n in names}


@pytest.mark.parametrize("name", ["inworld15-mini-mathieu", "inworld2-flash-mercedes"])
def test_the_request_names_the_model_of_the_voice(name: str) -> None:
    seen: list[httpx.Request] = []
    answer = {"audioContent": B64_MP3, "usage": {"processedCharactersCount": 7}}
    tts = InworldTTS("k", transport=transport(lambda r: httpx.Response(200, json=answer), seen))
    spec = VOICES[name]
    asyncio.run(limited(tts).synthesize(spec.request("Bonjour")))
    body = body_of(seen[0])
    assert body["modelId"] == spec.model and body["voiceId"] == spec.voice
    assert body["language"] == "fr-FR" and body["timestampType"] == "WORD"


def test_voices_of_every_language_for_cross_lingual() -> None:
    seen: list[httpx.Request] = []
    listing = {"voices": [{"voiceId": "Mercedes", "displayName": "Mercedes", "langCode": "ES_ES"}]}
    tts = InworldTTS("k", transport=transport(lambda r: httpx.Response(200, json=listing), seen))
    (voice,) = asyncio.run(tts.voices(""))
    assert "filter" not in seen[0].url.params and voice.language == "ES_ES"
    asyncio.run(tts.voices("fr-FR"))
    assert seen[1].url.params["filter"] == 'lang_code = "fr"'


# --- 2. the series « tuteurs-inworld » ------------------------------------------------------


def test_the_passage_has_formulas_and_numbers() -> None:
    passage = samples.tutors_passage()
    assert len(passage) == 6
    text = " ".join(passage.values())
    for said in ("pi", "au cube", "dh sur dt", "zéro virgule cinq", "mètre cube"):
        assert said in text


def test_cli_ecoute_tuteurs_inworld_simulated(tmp_path: Path, capsys) -> None:
    out = tmp_path / "voix"
    code = cli_main(
        ["voix", "ecoute", "--serie", "tuteurs-inworld", "--simule", "--sortie", str(out)]
    )
    assert code == 0
    printed = capsys.readouterr().out
    guess = float(printed.split("coût estimé ")[1].split(" $")[0])
    assert guess < samples.TUTEURS_INWORLD_BUDGET_USD == 0.40
    listing = json.loads((out / "echantillons.json").read_text("utf-8"))["echantillons"]
    assert len(listing) == 16 and {s["serie"] for s in listing} == {"tuteurs-inworld"}
    key = json.loads((out / "cle.json").read_text("utf-8"))["echantillons"]
    assert sorted(e["voix"] for e in key.values()) == sorted(samples.TUTEURS_INWORLD_VOICES)
    entry = next(iter(key.values()))
    assert entry["prix"] == "15 $ / million de caractères" and entry["horodatage"] == "natif"
    assert {"premier_son_s", "attente_mediane_s", "cout_par_min_usd"} <= set(entry)
    couts = (out / "couts.md").read_text("utf-8")
    assert "série tuteurs-inworld" in couts and "Premier son" in couts


def test_cli_ecoute_stops_before_its_cap(tmp_path: Path) -> None:
    out = tmp_path / "voix"
    argv = ["voix", "ecoute", "--serie", "tuteurs-inworld", "--simule", "--sortie", str(out)]
    assert cli_main([*argv, "--budget", "0.05"]) == 3
    key = json.loads((out / "cle.json").read_text("utf-8"))["echantillons"]
    assert 0 < len(key) < 16


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    try:
        yield TestClient(app)
    finally:
        get_settings.cache_clear()


def test_the_series_is_listed_by_the_api(tmp_path: Path, monkeypatch, client) -> None:
    from app.routes import voix as voix_routes

    out = tmp_path / "voix"
    cli_main(["voix", "ecoute", "--serie", "tuteurs-inworld", "--simule", "--sortie", str(out)])
    monkeypatch.setattr(voix_routes, "samples_dir", lambda simulated: out)
    listing = client.get("/voix/echantillons?simule=1").json()["echantillons"]
    assert {s["serie"] for s in listing} == {"tuteurs-inworld"} and len(listing) == 16
    assert all("voix" not in s for s in listing)  # blind: the voice only in the key


# --- 3. a set of tutor voices ---------------------------------------------------------------


def test_each_tutor_has_an_inworld_voice_of_its_gender() -> None:
    tutors = load_tutors(voices=set(VOICES)).tutors
    for tutor in tutors.values():
        spec = VOICES[tutor.sets["inworld"]]
        assert spec.provider == "inworld"
        assert spec.timbre == ("aigue" if tutor.gender == "femme" else "grave")
    switched = load_tutors(voices=set(VOICES), forced_voice="inworld").tutors
    assert {t: s.voice for t, s in switched.items()} == {
        t: s.sets["inworld"] for t, s in tutors.items()
    }
    # a single voice for every tutor still works (11/12)
    one = load_tutors(voices=set(VOICES), forced_voice="pocket-estelle").tutors
    assert {s.voice for s in one.values()} == {"pocket-estelle"}


def test_an_unknown_voice_of_a_set_is_refused(tmp_path: Path) -> None:
    raw = (Path(generation.__file__).parents[2] / "config" / "tuteurs.toml").read_text("utf-8")
    bad = tmp_path / "tuteurs.toml"
    bad.write_text(raw.replace('"inworld15-mini-mathieu"', '"inworld-inconnue"'), "utf-8")
    with pytest.raises(ValueError, match="voix_inworld"):
        load_tutors(bad, voices=set(VOICES))


# --- 4. the backup chain Inworld → Pocket, Speechify cut -------------------------------------


class Provider(FakeTTS):
    """Stands for a provider: fails with `error` when there is one."""

    def __init__(self, name: str, error: Exception | None = None) -> None:
        super().__init__()
        self.name, self.error = name, error
        self.calls: list[TTSRequest] = []

    async def synthesize(self, request: TTSRequest):
        self.calls.append(request)
        if self.error is not None:
            raise self.error
        return await super().synthesize(request)

    async def warm(self) -> None:
        return None


@pytest.fixture
def providers(monkeypatch: pytest.MonkeyPatch) -> dict[str, Provider]:
    made: dict[str, Provider] = {}

    def get_tts(provider: str = ""):
        made.setdefault(provider, Provider(provider))
        return limited(made[provider])

    monkeypatch.setattr(generation, "get_tts", get_tts)
    monkeypatch.setattr(voices_module, "provider_available", lambda name: True)
    return made


def chain_settings(tmp_path: Path, **kw) -> Settings:
    return settings(
        voix_secours="inworld,pocket-estelle",
        voix_cache_dir=str(tmp_path),
        tts_provider="registre",
        **kw,
    )


def test_the_chain_with_speechify_cut(tmp_path: Path, providers) -> None:
    conf = chain_settings(tmp_path, voix_fournisseurs_coupes="Speechify")
    assert cut_providers(conf) == {"speechify"}
    samuel = get_tutors(settings()).tutors["samuel"]
    v = generation.lesson_voice(conf, samuel.voice, "L1", "e7", True, samuel)
    # the tutor's Inworld voice speaks from the start (no failing Speechify call), then Pocket
    assert v.spec.name == samuel.sets["inworld"] and v.tts.name == "inworld"
    assert [(s.name, t.name) for s, t in v.backups] == [("pocket-estelle", "pocket")]


def test_the_chain_without_cut_and_without_a_tutor(tmp_path: Path, providers) -> None:
    conf = chain_settings(tmp_path)
    lea = get_tutors(settings()).tutors["lea"]
    v = generation.lesson_voice(conf, lea.voice, "L1", "e7", True, lea)
    assert v.spec.name == "speechify-lea"
    assert [s.name for s, _ in v.backups] == [lea.sets["inworld"], "pocket-estelle"]
    # no tutor (a voice asked by name): `inworld` names no voice, Pocket only
    v = generation.lesson_voice(conf, "speechify-romain", "L1", "e7", True)
    assert [s.name for s, _ in v.backups] == ["pocket-estelle"]
    # the backups never repeat the main voice nor a cut provider
    assert backup_voices(conf, {"inworld": "speechify-romain"}, "speechify-romain") == [
        VOICES["pocket-estelle"]
    ]
    cut = settings(voix_secours="inworld,pocket-estelle", voix_fournisseurs_coupes="pocket")
    assert [s.name for s in backup_voices(cut, lea.sets)] == [lea.sets["inworld"]]


def test_a_cut_voice_without_backup_is_kept(tmp_path: Path, providers) -> None:
    conf = settings(voix_fournisseurs_coupes="speechify", voix_cache_dir=str(tmp_path))
    v = generation.lesson_voice(conf, "speechify-romain", "L1", "e7", True)
    assert v.spec.name == "speechify-romain" and v.backups == []


def voice_with_chain(tmp_path: Path, main: Provider, inworld: Provider, pocket: Provider):
    v = LessonVoice(
        VOICES["speechify-romain"], limited(main), VoiceCache(tmp_path), MemoryTtsJournal()
    )
    v.backups = [
        (VOICES["inworld15-mini-etienne"], limited(inworld)),
        (VOICES["pocket-estelle"], limited(pocket)),
    ]
    return v


async def test_a_failed_sentence_goes_to_inworld_first(tmp_path: Path) -> None:
    main = Provider("speechify", ProviderCreditError(402, "payment required"))
    inworld, pocket = Provider("inworld"), Provider("pocket")
    v = voice_with_chain(tmp_path, main, inworld, pocket)
    said = await v.say(TEXT, "s1-0")
    assert said is not None and said.hash == fingerprint(VOICES["inworld15-mini-etienne"], TEXT)
    assert len(inworld.calls) == 1 and pocket.calls == []
    ok = [r for r in v.journal.records if r.outcome == "ok"]
    assert [r.voice for r in ok] == ["inworld15-mini-etienne"]
    assert ok[0].error.startswith("secours de speechify-romain")
    assert ok[0].cost_usd == pytest.approx(len(TEXT) * 15 / 1_000_000)


async def test_then_pocket_when_inworld_fails_too(tmp_path: Path) -> None:
    main = Provider("speechify", ProviderHTTPError(503, "unavailable"))
    inworld = Provider("inworld", ProviderHTTPError(500, "boom"))
    pocket = Provider("pocket")
    v = voice_with_chain(tmp_path, main, inworld, pocket)
    said = await v.say(TEXT)
    assert said is not None and said.hash == fingerprint(VOICES["pocket-estelle"], TEXT)
    assert [(r.voice, r.outcome) for r in v.journal.records] == [
        ("speechify-romain", "erreur"),
        ("inworld15-mini-etienne", "erreur"),
        ("pocket-estelle", "ok"),
    ]
    # the cache only finds a phrase under one of the chain's voices
    assert (await v.cached_beat(TEXT))["url"] == said.url


async def test_a_change_of_tutor_takes_its_provider_and_chain(tmp_path: Path, providers) -> None:
    conf = chain_settings(tmp_path, voix_fournisseurs_coupes="speechify")
    tutors = get_tutors(settings()).tutors
    v = generation.lesson_voice(conf, tutors["samuel"].voice, "L1", "e7", True, tutors["samuel"])
    spec, chain = generation.voice_chain(conf, tutors["lea"].voice, tutors["lea"])
    tts = generation._tts_for(conf, spec)
    v.switch(spec, tts, generation._backups(conf, chain, tts))
    assert v.spec.name == tutors["lea"].sets["inworld"] and v.tts.name == "inworld"
    assert [s.name for s, _ in v.backups] == ["pocket-estelle"]


# --- 5. word timings and cost of an Inworld voice --------------------------------------------


async def test_inworld_word_timings_reach_the_subtitles(tmp_path: Path) -> None:
    words = ["Donc", "dh", "sur", "dt", "vaut", "zéro", "virgule", "cinq", "sur", "pi."]
    answer = {
        "audioContent": B64_MP3,
        "usage": {"processedCharactersCount": len(TEXT), "modelId": "inworld-tts-1.5-mini"},
        "timestampInfo": {
            "wordAlignment": {
                "words": words,
                "wordStartTimeSeconds": [i * 0.3 for i in range(len(words))],
                "wordEndTimeSeconds": [i * 0.3 + 0.25 for i in range(len(words))],
            }
        },
    }
    seen: list[httpx.Request] = []
    tts = InworldTTS("k", transport=transport(lambda r: httpx.Response(200, json=answer), seen))
    spec = VOICES["inworld15-mini-etienne"]
    v = LessonVoice(spec, limited(tts), VoiceCache(tmp_path), MemoryTtsJournal(), "L1", "e7")
    beat = await v.beat("s1", "Donc $\\frac{dh}{dt}$ vaut 0,5 sur $\\pi$.")
    assert beat is not None and beat["words"]  # timed by Inworld, not estimated
    assert beat["words"][0]["start"] == 0.0
    (record,) = v.journal.records
    assert record.provider == "inworld" and record.model == "inworld-tts-1.5-mini"
    assert record.cost_usd == pytest.approx(len(TEXT) * 15 / 1_000_000)
    assert v.summary()["voice_cost_usd"] == pytest.approx(record.cost_usd, abs=1e-6)
    # said again: from the cache, nothing billed
    await v.beat("s2", "Donc $\\frac{dh}{dt}$ vaut 0,5 sur $\\pi$.")
    assert len(seen) == 1


# --- 6. relances and greeting with the new voices --------------------------------------------


def relances_args(tmp_path: Path, **kw) -> argparse.Namespace:
    base = {"tuteur": "", "budget": 1.0, "sortie": tmp_path, "simule": True, "jeu": "inworld"}
    return argparse.Namespace(**{**base, "estimer": False, **kw})


async def test_relances_with_the_inworld_set(tmp_path: Path, capsys) -> None:
    from app.routes.voix import HELLO_BARE, HELLO_FIXED

    assert await voice_cli.relances(relances_args(tmp_path, estimer=True)) == 0
    first = capsys.readouterr().out
    assert "coût estimé" in first and "inworld" in first
    assert not VoiceCache(tmp_path).get(fingerprint(VOICES["pocket-estelle"], "x"))
    made: list[str] = []

    def tts_for(spec):
        made.append(spec.name)
        return limited(FakeTTS())

    assert await voice_cli.relances(relances_args(tmp_path), tts_for) == 0
    tutors = get_tutors(settings()).tutors
    assert made == [t.sets["inworld"] for t in tutors.values()]  # no Gribou with a set
    cache = VoiceCache(tmp_path)
    lea = tutors["lea"]
    spec = VOICES[lea.sets["inworld"]]
    for text in (lea.phrase("bonne.0"), lea.presentation, HELLO_FIXED, HELLO_BARE):
        assert cache.get(fingerprint(spec, spoken_text(text))) is not None
    # a lesson voice with the Inworld voice finds them without any call
    v = LessonVoice(spec, limited(Provider("inworld", ProviderHTTPError(500))), cache)
    assert (await v.cached_beat(lea.phrase("bonne.0"))) is not None
    # nothing left to say
    await voice_cli.relances(relances_args(tmp_path, estimer=True))
    assert "À dire : 0 phrases" in capsys.readouterr().out


async def test_relances_refuse_a_set_a_tutor_lacks(tmp_path: Path, monkeypatch) -> None:
    assert await voice_cli.relances(relances_args(tmp_path, jeu="elevenlabs")) == 2


def test_settings_by_default_change_nothing() -> None:
    conf = settings()
    assert conf.voix_fournisseurs_coupes == "" and conf.voix_secours == ""
    assert backup_voices(conf) == []
    assert get_voices(conf)["speechify-romain"].provider == "speechify"
