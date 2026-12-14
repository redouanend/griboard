"""`cli voix …` commands (S11), registered by app/scenario/cli.py:

- `voix normaliser [--dossier D] [--sonie -16]` (P2), also `uv run python -m app.voice.cli
  normaliser`: every sentence of the voice cache brought to VOIX_SONIE_LUFS (ffmpeg, no call).
- `voix lister [--fournisseur gemini|google|speechify|inworld|tous]`: the French voices of
  each provider (free calls), to check the ids of `config/voix.toml` before a run.
- `voix echantillons [--voix a,b | tous] [--budget 2] [--sortie D] [--simule]`: the six
  test phrases × each voice; `--lecon reservoir --voix a,b`: a whole lesson.
- `voix relances [--tuteur x] [--budget 0.10] [--simule]` (S11d): the preview and the short
  phrases of each tutor said in advance into the lesson cache (≈ 0.05 $ for the four); a
  phrase already cached is skipped; stops before going over the budget. D4: stops at once
  when the provider says its credit is spent (HTTP 402 / `payment_required`), exit code 4.
  S12b: Gribou's opening phrases and reactions too (S13h: reactions back), in its own voice
  (`--tuteur gribou`: only them).
- `voix gribou [--serie gribou|gribou2] [--voix a,b | candidates] [--budget 0.05] [--sortie D]
  [--simule]` (S12b): Gribou's candidate voices (the `<serie>-*` of config/voix.toml) on four
  of its phrases, in the samples folder, series « gribou » or « gribou2 » (S13f: other
  providers) of /dev/voix (blind, like `echantillons`); price and cost per lesson after
  « Révéler » and in couts.md.
- `voix groupes [--voix a,b | tuteurs] [--budget 0.15] [--sortie D] [--simule]` (SN1): three
  passages said sentence by sentence and as one group by the tutors' voices (series
  « groupes » of /dev/voix, blind); stops before going over the budget.
- `voix libres [--voix a,b | pocket] [--reference] [--budget 0.10] [--sortie D] [--simule]`
  (SV1): the open-source voices computed on this PC (the `pocket-*` of config/voix.toml, 0 $),
  on the tutors' phrases plus three hard ones, series « libres » of /dev/voix (blind), with the
  compute time per second of audio. `--reference` adds Speechify Léa and Romain to the series
  (real cost, ≈ 0.04 $). Needs `uv sync --extra voix-libres` (not with `--simule`).
- `voix ecoute [--voix a,b | ecoute] [--budget 1] [--sortie D] [--simule]` (SV2): the whole
  lesson `reservoir` (its sentences as the voice reads them) by Speechify Romain, Inworld
  TTS-1.5 Max and Mini and Voxtral TTS, series « lecon-2 » of /dev/voix (blind); price, cost
  per minute of speech and wait before the first sound after « Révéler » and in couts.md.
  Stops before going over the budget (1 $); a run started again skips what exists.
"""

import argparse
import asyncio
from pathlib import Path

from app.config import get_settings
from app.providers.errors import ProviderError, ProviderHTTPError
from app.providers.tts import PROVIDERS, build_tts, get_tts
from app.providers.voices import estimate, get_voices
from app.voice import samples


def add_parser(sub: argparse._SubParsersAction) -> None:
    voix = sub.add_parser("voix", help="voices (S11): list them, generate samples")
    vsub = voix.add_subparsers(dest="voix_command", required=True)
    _normaliser_parser(vsub)
    lst = vsub.add_parser("lister", help="French voices of each provider (free)")
    real = [p for p in PROVIDERS if p != "fake"]
    lst.add_argument("--fournisseur", default="tous", choices=[*real, "tous"])
    ech = vsub.add_parser("echantillons", help="voice samples to compare (blind)")
    ech.add_argument("--voix", default="tous", help="short names of config/voix.toml")
    ech.add_argument("--budget", type=float, default=None, help="dollars (default: .env)")
    ech.add_argument("--sortie", type=Path, default=None)
    ech.add_argument("--simule", action="store_true", help="fake voices, no API call")
    ech.add_argument("--lecon", default="", help="a whole example lesson, e.g. reservoir")
    rel = vsub.add_parser("relances", help="tutors' phrases said in advance (cache)")
    rel.add_argument("--tuteur", default="", help="one tutor id, or gribou (default: all)")
    rel.add_argument("--budget", type=float, default=0.10, help="dollars")
    rel.add_argument("--sortie", type=Path, default=None, help="cache folder")
    rel.add_argument("--simule", action="store_true", help="fake voice, no API call")
    gri = vsub.add_parser("gribou", help="Gribou's candidate voices (blind samples)")
    gri.add_argument("--voix", default="candidates", help="short names (default: <serie>-*)")
    gri.add_argument("--serie", default="gribou", help="gribou (S12b) or gribou2 (S13f)")
    gri.add_argument("--budget", type=float, default=0.05, help="dollars")
    gri.add_argument("--sortie", type=Path, default=None)
    gri.add_argument("--simule", action="store_true", help="fake voices, no API call")
    grp = vsub.add_parser("groupes", help="sentence by sentence against groups (SN1, blind)")
    grp.add_argument("--voix", default="tuteurs", help="short names (default: the tutors')")
    grp.add_argument("--budget", type=float, default=0.15, help="dollars")
    grp.add_argument("--sortie", type=Path, default=None)
    grp.add_argument("--simule", action="store_true", help="fake voices, no API call")
    lib = vsub.add_parser("libres", help="open-source voices on this PC (SV1, blind samples)")
    lib.add_argument("--voix", default="pocket", help="short names (default: pocket-*)")
    lib.add_argument(
        "--reference", action="store_true", help="also Speechify Léa and Romain (≈ 0.04 $)"
    )
    lib.add_argument("--budget", type=float, default=0.10, help="dollars (Speechify only)")
    lib.add_argument("--sortie", type=Path, default=None)
    lib.add_argument("--simule", action="store_true", help="fake voices, no model")
    eco = vsub.add_parser("ecoute", help="a whole lesson heard blind (SV2, series lecon-2)")
    eco.add_argument("--voix", default="ecoute", help="short names (default: the 4 of SV2)")
    eco.add_argument("--budget", type=float, default=samples.LECON2_BUDGET_USD, help="dollars")
    eco.add_argument("--sortie", type=Path, default=None)
    eco.add_argument("--simule", action="store_true", help="fake voices, no API call")


LIBRES_REFERENCE = ("speechify-lea", "speechify-romain")


def tutor_voices(settings) -> list[str]:
    """SN1: the voices of the tutors (config/tuteurs.toml), in the order of the file."""
    import tomllib

    path = Path(
        settings.tuteurs_file or Path(__file__).resolve().parents[2] / "config/tuteurs.toml"
    )
    tutors = tomllib.loads(path.read_text(encoding="utf-8")).get("tuteur", {})
    return list(dict.fromkeys(t["voix"] for t in tutors.values() if t.get("voix")))


def _normaliser_parser(sub: argparse._SubParsersAction) -> None:
    norm = sub.add_parser("normaliser", help="the voice cache at VOIX_SONIE_LUFS (no call)")
    norm.add_argument("--dossier", type=Path, default=None, help="cache folder (default: .env)")
    norm.add_argument("--sonie", type=float, default=None, help="LUFS (default: .env)")


def normaliser(args: argparse.Namespace) -> int:
    """P2: every sentence of the cache brought to VOIX_SONIE_LUFS, without the provider."""
    from app.voice import loudness
    from app.voice.lesson import DEFAULT_CACHE_DIR

    settings = get_settings()
    target = settings.voix_sonie_lufs if args.sonie is None else args.sonie
    if target >= 0:
        print("VOIX_SONIE_LUFS vaut 0 ou plus : pas de normalisation")
        return 0
    if not loudness.available():
        print("ffmpeg introuvable : installe-le (winget install Gyan.FFmpeg) puis relance")
        return 2
    folder = args.dossier or Path(settings.voix_cache_dir or DEFAULT_CACHE_DIR)
    if not folder.is_dir():
        print(f"dossier introuvable : {folder}")
        return 2
    _, _, failed = asyncio.run(loudness.normalize_cache(folder, target))
    return 1 if failed else 0


def run(args: argparse.Namespace) -> int:
    if args.voix_command == "normaliser":
        return normaliser(args)
    if args.voix_command == "lister":
        return _lister(args)
    if args.voix_command == "relances":
        return asyncio.run(relances(args))
    if args.voix_command == "gribou":
        args.serie = getattr(args, "serie", samples.GRIBOU_SERIES)
        if args.serie not in samples.GRIBOU_SERIES_ALL:
            print(f"série inconnue : {args.serie} ({', '.join(samples.GRIBOU_SERIES_ALL)})")
            return 2
        if args.voix == "candidates":
            args.voix = ",".join(n for n in get_voices() if n.startswith(f"{args.serie}-"))
        args.lecon = ""
        return _echantillons(args)
    if args.voix_command == "groupes":  # SN1
        args.serie, args.lecon = samples.GROUPES_SERIES, ""
        if args.voix == "tuteurs":
            args.voix = ",".join(tutor_voices(get_settings()))
        return _echantillons(args)
    if args.voix_command == "libres":
        args.serie, args.lecon = samples.LIBRES_SERIES, ""
        if args.voix == "pocket":
            args.voix = ",".join(n for n in get_voices() if n.startswith("pocket-"))
        if args.reference:
            args.voix = ",".join([args.voix, *LIBRES_REFERENCE])
        return _echantillons(args)
    if args.voix_command == "ecoute":  # SV2
        args.serie, args.lecon = samples.LECON2_SERIES, samples.LECON2_LESSON
        if args.voix == "ecoute":
            args.voix = ",".join(samples.LECON2_VOICES)
    return _echantillons(args)


SIMULATED_CACHE = Path(__file__).resolve().parents[2] / "voix-cache-simule"


# D4: the exit code of `voix relances` when the provider's credit is spent
OUT_OF_CREDIT = 4


def out_of_credit(err: BaseException | None) -> bool:
    """D4: a synthesis refused for lack of credit (HTTP 402, Speechify's `payment_required`)."""
    if not isinstance(err, ProviderHTTPError):
        return False
    return err.status == 402 or "payment_required" in str(err)


async def relances(args: argparse.Namespace, tts_for=None) -> int:
    """Says the phrases of the tutors into the cache, under the budget (see the docstring)."""
    from app.providers.limits import Priority
    from app.providers.tts import LimitedTTS
    from app.voice.gribou import get_gribou
    from app.voice.lesson import DEFAULT_CACHE_DIR, LessonVoice, VoiceCache, fingerprint
    from app.voice.speech import spoken_text
    from app.voice.tutors import get_tutors

    settings = get_settings()
    found = get_tutors(settings)
    gribou = get_gribou(settings)
    with_gribou = args.tuteur in ("", "gribou")
    ids = [] if args.tuteur == "gribou" else [args.tuteur] if args.tuteur else list(found.tutors)
    unknown = [i for i in ids if i not in found.tutors]
    if unknown:
        print(f"tuteurs inconnus : {', '.join(unknown)} (connus : {', '.join(found.tutors)})")
        return 2
    folder = args.sortie or (
        SIMULATED_CACHE if args.simule else Path(settings.voix_cache_dir or DEFAULT_CACHE_DIR)
    )
    cache = VoiceCache(folder)
    voices = get_voices(settings)
    spent, said, kept, code = 0.0, 0, 0, 0
    # (id, name, voice, keys, text of a key, series): the tutors, then Gribou (S12b)
    speakers = [
        (t.id, t.name, t.voice, t.keys(), t.phrase, "relances")
        for t in (found.tutors[i] for i in ids)
    ]
    if with_gribou:
        speakers.append(("gribou", "Gribou", gribou.voice, gribou.keys(), gribou.phrase, "gribou"))
    for tid, name, voice_name, keys, phrase_of, series in speakers:
        spec = voices[voice_name]
        if tts_for is not None:
            tts: LimitedTTS = tts_for(spec)
        else:
            tts = build_tts(settings, "fake") if args.simule else get_tts(provider=spec.provider)
        voice = LessonVoice(spec, tts, cache, priority=Priority.LIBRARY, series=series)
        for key in keys:
            # R32: cached as the routes say it (`spoken_text`): `?cache=seul` finds it
            # (a phrase cached as written before R32 is kept: `cached_beat` finds it too)
            written = phrase_of(key) or ""
            text = spoken_text(written)
            if not text:
                continue
            if any(cache.get(fingerprint(spec, t)) is not None for t in (text, written)):
                kept += 1
                continue
            if spent + estimate(spec, text) > args.budget:
                print(f"Arrêt : plafond de {args.budget:.2f} $ atteint ({spent:.4f} $ dépensés)")
                return 3
            before = voice.cost_usd
            voice.last_error = None
            if await voice.say(text, f"{tid}:{key}") is None:
                if out_of_credit(voice.last_error):  # D4: the next phrases would fail too
                    print(f"Crédit épuisé chez {spec.provider} : arrêt ({spent:.4f} $ dépensés)")
                    return OUT_OF_CREDIT
                code = 1
                print(f"  {name} {key} : ERREUR")
                continue
            spent += voice.cost_usd - before
            said += 1
        print(f"{name} ({spec.name}) : {len(keys)} phrases")
    print(f"Dites : {said}, déjà en cache : {kept}, dépensé : {spent:.4f} $ ; cache : {folder}")
    return code


def _lister(args: argparse.Namespace) -> int:
    wanted = (
        [p for p in PROVIDERS if p != "fake"] if args.fournisseur == "tous" else [args.fournisseur]
    )
    registry = get_voices()
    failed = 0
    for provider in wanted:
        used = {v.voice for v in registry.values() if v.provider == provider}
        try:
            voices = asyncio.run(get_tts(provider=provider).voices("fr-FR"))
        except (ProviderError, OSError) as err:
            failed += 1
            print(f"{provider} : ERREUR {type(err).__name__}: {err}")
            continue
        print(f"{provider} : {len(voices)} voix")
        for v in voices:
            mark = "  <- dans voix.toml" if v.id in used else ""
            print(f"  {v.id} | {v.name} | {v.gender} | {v.language} | {v.detail}{mark}")
        missing = used - {v.id for v in voices}
        if missing and provider != "gemini":
            print(f"  ABSENTES de la liste : {', '.join(sorted(missing))}")
    return 1 if failed else 0


def _echantillons(args: argparse.Namespace) -> int:
    settings = get_settings()
    registry = get_voices(settings)
    if args.voix == "tous":
        if args.lecon:
            print("--lecon demande --voix a,b (les deux voix les mieux placées)")
            return 2
        names = list(registry)
    else:
        names = [n.strip() for n in args.voix.split(",") if n.strip()]
    unknown = [n for n in names if n not in registry]
    if unknown:
        print(f"voix inconnues : {', '.join(unknown)} (connues : {', '.join(registry)})")
        return 2
    budget = args.budget if args.budget is not None else settings.voice_samples_budget_usd
    out = (
        args.sortie
        or (Path(settings.voix_dir) if settings.voix_dir and not args.simule else None)
        or (samples.SIMULATED_DIR if args.simule else samples.DEFAULT_DIR)
    )
    shared = {}

    def tts_for(provider: str):
        key = "fake" if args.simule else provider
        if key not in shared:
            shared[key] = build_tts(settings, key) if args.simule else get_tts(provider=key)
        return shared[key]

    try:
        sample_run = samples.SampleRun(
            out, [registry[n] for n in names], tts_for, budget, simulated=args.simule
        )
    except ValueError as err:
        print(err)
        return 2
    print(
        f"Échantillons dans {out} (plafond de ce lancement {budget:.2f} $ ; déjà dépensé "
        f"dans le dossier {sample_run.journal.spent_usd:.4f} $)"
    )
    code = 0
    try:
        if getattr(args, "serie", "") == samples.LECON2_SERIES:  # SV2: as said in a lesson
            phrases = samples.spoken_phrases(args.lecon)
            guess = sum(estimate(v, t) for v in sample_run.voices for t in phrases.values())
            print(
                f"Leçon {args.lecon} : {len(phrases)} phrases, "
                f"{sum(len(t) for t in phrases.values())} caractères par voix ; "
                f"coût estimé {guess:.3f} $ pour {len(sample_run.voices)} voix"
            )
            asyncio.run(sample_run.lesson(args.lecon, phrases, samples.LECON2_SERIES))
        elif args.lecon:
            phrases = samples.lesson_phrases(args.lecon)
            asyncio.run(sample_run.lesson(args.lecon, phrases))
        else:
            serie = getattr(args, "serie", samples.PHRASES_SERIES)
            texts = samples.GRIBOU_PHRASES if serie in samples.GRIBOU_SERIES_ALL else None
            if serie == samples.LIBRES_SERIES:
                texts = samples.LIBRES_PHRASES
                _warm(sample_run, tts_for)
            if serie == samples.GROUPES_SERIES:
                asyncio.run(sample_run.groups())
            else:
                asyncio.run(sample_run.phrases(texts, serie))
    except samples.BudgetReached as err:
        print(f"Arrêt : {err}")
        code = 3
    except (FileNotFoundError, ProviderError) as err:
        print(err)
        return 2
    sample_run._save()
    print(
        f"Dépensé en tout : {sample_run.journal.spent_usd:.4f} $ ; {len(sample_run.key)} "
        f"échantillons ; coûts dans {out / 'couts.md'}"
    )
    if sample_run.failed:
        print("Voix en erreur : " + ", ".join(sorted(sample_run.failed)))
        code = code or 1
    return code


def _warm(sample_run: samples.SampleRun, tts_for) -> None:
    """SV1: load the local models before the first sample (its time is not counted)."""
    for provider in sorted({v.provider for v in sample_run.voices if v.local}):
        print(f"Chargement du modèle {provider} (le premier lancement le télécharge)…")
        asyncio.run(tts_for(provider).warm())


def main(argv: list[str] | None = None) -> int:
    """`uv run python -m app.voice.cli normaliser [--dossier D] [--sonie -16]` (P2); the other
    commands go through `app.scenario.cli voix …`."""
    parser = argparse.ArgumentParser(prog="app.voice.cli")
    sub = parser.add_subparsers(dest="voix_command", required=True)
    _normaliser_parser(sub)
    return normaliser(parser.parse_args(argv))


if __name__ == "__main__":
    raise SystemExit(main())
