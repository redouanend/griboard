"""`cli voix …` commands (S11), registered by app/scenario/cli.py:

- `voix lister [--fournisseur gemini|google|speechify|inworld|tous]`: the French voices of
  each provider (free calls), to check the ids of `config/voix.toml` before a run.
- `voix echantillons [--voix a,b | tous] [--budget 2] [--sortie D] [--simule]`: the six
  test phrases × each voice; `--lecon reservoir --voix a,b`: a whole lesson.
"""

import argparse
import asyncio
from pathlib import Path

from app.config import get_settings
from app.providers.errors import ProviderError
from app.providers.tts import PROVIDERS, build_tts, get_tts
from app.providers.voices import get_voices
from app.voice import samples


def add_parser(sub: argparse._SubParsersAction) -> None:
    voix = sub.add_parser("voix", help="voices (S11): list them, generate samples")
    vsub = voix.add_subparsers(dest="voix_command", required=True)
    lst = vsub.add_parser("lister", help="French voices of each provider (free)")
    real = [p for p in PROVIDERS if p != "fake"]
    lst.add_argument("--fournisseur", default="tous", choices=[*real, "tous"])
    ech = vsub.add_parser("echantillons", help="voice samples to compare (blind)")
    ech.add_argument("--voix", default="tous", help="short names of config/voix.toml")
    ech.add_argument("--budget", type=float, default=None, help="dollars (default: .env)")
    ech.add_argument("--sortie", type=Path, default=None)
    ech.add_argument("--simule", action="store_true", help="fake voices, no API call")
    ech.add_argument("--lecon", default="", help="a whole example lesson, e.g. reservoir")


def run(args: argparse.Namespace) -> int:
    if args.voix_command == "lister":
        return _lister(args)
    return _echantillons(args)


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
        f"Échantillons dans {out} (plafond {budget:.2f} $, déjà dépensé "
        f"{sample_run.journal.spent_usd:.4f} $)"
    )
    code = 0
    try:
        if args.lecon:
            phrases = samples.lesson_phrases(args.lecon)
            asyncio.run(sample_run.lesson(args.lecon, phrases))
        else:
            asyncio.run(sample_run.phrases())
    except samples.BudgetReached as err:
        print(f"Arrêt : {err}")
        code = 3
    except FileNotFoundError as err:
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
