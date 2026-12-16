"""Command line (run from api/):

- `uv run python -m app.scenario.cli valider <file.json> [--no-fix] [--json]`: prints the
  report (fixes, then errors); exit code 0 when the scenario is valid, 1 otherwise.
- `uv run python -m app.scenario.cli index [--write | --check | --taille]`: the generated
  blocks of docs/PROMPT_SCENARIO.md (element signatures, `lib:` symbols, annexed examples);
  `--write` rewrites them in the prompt, `--check` exits 1 if the prompt is out of date,
  `--taille` prints its estimated size in tokens.
- `uv run python -m app.scenario.cli recette [--dir D] [--captures C] [--out RAPPORT.md]`:
  validates docs/recette/scenarios/NN-*.json and writes docs/recette/RAPPORT.md (exit 0 even
  when scenarios are invalid: the report says so; 1 only if the report cannot be written).
- `uv run python -m app.scenario.cli generer --enonce NN --modele haiku [--cascade haiku,sonnet]
  [--simule] [--sortie D]`: one lesson by the API (S08); prints tokens, cost, delays, repairs.
- `uv run python -m app.scenario.cli comparer --modeles haiku,cascade,sonnet --enonces 01,02
  --budget 15 --sortie docs/recette/comparaison [--simule]`: the model comparison (S08b),
  resumable, stopped before the budget is exceeded. `--fil [--format-force]` (S08k2, S08m):
  lessons « au fil » played by a simulated student (fil_compare.py, SYNTHESE-FIL.md);
  `--alterner-format` (S08l): forced format on one statement out of two.
- `uv run python -m app.scenario.cli comparer --modeles haiku --fichier F[,F2] [--pages 1-3]
  [--sans-escalade] [--simule]` (S09): the reading alone of a photo / PDF (pages, images,
  tokens, cost, escalation); the readings go to docs/recette/entrees-locales/lectures/
  (not tracked by git: they hold the text of the documents). S10: Word, slides and text files
  too; `--lien L[,L2] [--debut 10:00 --fin 30:00]`: a web page or a YouTube video (summed up by
  ROLE_VIDEO, Gemini, then read; the summary is kept in VIDEO_CACHE_DIR).
- `uv run python -m app.scenario.cli rapport --dossier D`: RAPPORT.md of one compared model
  (validation, captures of web/e2e/captures/<folder name>, generation figures).
- `uv run python -m app.scenario.cli ping [--fournisseur anthropic|gemini|openrouter|tous]`:
  checks the API keys with a few tokens.
- `uv run python -m app.scenario.cli contenu --enonces docs/recette/contenu/ENONCES-Q2.md
  [--reel] [--budget 2] [--seulement maths-lycee,svt] [--sortie D | --dossier q3-2026-12-13]`
  (Q2; Q3: `--dossier`, a folder name under docs/recette/contenu/; Q4: `--eleve erreurs`, a
  student who errs, on the 8 lessons of ELEVE-ERREURS.md): whole lessons written to be read
  (banc_contenu.py); simulated models without `--reel`. M1: `--modele haiku|sonnet|opus`
  (scenario and escalation, this bench only; out `visuel-<modele>-<date>`).
- `uv run python -m app.scenario.cli exporter [--lecon ID] [--dernieres N] [--dossier D] [--zip]`
  (O1): the lessons played, one readable Markdown file each in docs/recette/scripts/ (never
  in git), read from the database (generation/scripts.py); no call to any model.
- `uv run python -m app.scenario.cli voix lister|echantillons …` (S11): see app/voice/cli.py.
"""

import argparse
import json
import re
import sys
from pathlib import Path

from . import prompt, recette
from .validate import validate_scenario


def _valider(args: argparse.Namespace) -> int:
    try:
        raw = json.loads(args.file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        print(f"cannot read {args.file}: {err}", file=sys.stderr)
        return 1
    report = validate_scenario(raw, fix=not args.no_fix)
    if args.json:
        print(json.dumps(report.full(), ensure_ascii=False, indent=1))
    else:
        for f in report.fixes:
            print(f)
        for e in report.errors:
            print(e)
        dark = len(report.dark)
        print(
            f"{'ok' if report.ok else 'invalid'}: {len(report.fixes)} fix(es), "
            f"{len(report.errors)} error(s), {dark} dark color version(s)"
        )
    return 0 if report.ok else 1


def _index(args: argparse.Namespace) -> int:
    path: Path = args.prompt
    current = path.read_text(encoding="utf-8")
    fresh = prompt.render(current)
    if args.write:
        if fresh != current:
            path.write_text(fresh, encoding="utf-8", newline="\n")
        print(f"{path.name} written")
    elif args.check:
        if fresh != current:
            print(f"{path.name} is out of date: run `python -m app.scenario.cli index --write`")
            return 1
        print(f"{path.name} is up to date")
    if args.taille or args.write:
        s = prompt.prompt_sizes(fresh)
        print(
            f"prompt: {s['chars']} chars, ~{s['tokens']} tokens "
            f"(~{s['tokens_without_examples']} without the examples)"
        )
    if not (args.write or args.check or args.taille):
        print(prompt.index_block())
    return 0


def _recette(args: argparse.Namespace) -> int:
    rows = recette.run(args.dir, args.captures)
    text = recette.render_report(rows, args.dir, args.captures, args.out)
    try:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text, encoding="utf-8", newline="\n")
    except OSError as err:
        print(f"cannot write {args.out}: {err}", file=sys.stderr)
        return 1
    print(recette.summary(rows))
    print(f"report: {args.out}")
    return 0


def _nums(text: str) -> list[int]:
    if text in ("", "tous"):  # every statement of ENONCES.md (18 since S08d)
        return [s.num for s in recette.read_statements()] or list(range(1, 17))
    return [int(n) for n in text.split(",") if n.strip()]


def _llm_for(simulated: bool):
    from app.providers.llm import get_llm

    if simulated:
        return lambda spec: get_llm(provider="simule")
    return lambda spec: get_llm(provider=spec.provider)


def _generer(args: argparse.Namespace) -> int:
    import asyncio

    from app.config import get_settings
    from app.generation.compare import (
        Target,
        file_name,
        lesson_request,
        make_generator,
        save_lesson,
    )
    from app.generation.duo import DuoResult
    from app.generation.journal import MemoryJournal
    from app.providers.registry import get_registry

    settings = get_settings()
    registry = get_registry(settings)
    names = args.cascade.split(",") if args.cascade else list(registry.chain(args.modele))
    duo = None if args.cascade else registry.duos.get(args.modele)
    target = Target(args.modele, [registry.get(n) for n in names], duo)
    statements = {s.num: s for s in recette.read_statements()}
    if args.enonce not in statements:
        print(f"statement {args.enonce} not found in ENONCES.md", file=sys.stderr)
        return 1
    generator = make_generator(
        target,
        _llm_for(args.simule),
        MemoryJournal(),
        None,
        settings.max_reprises,
        settings.cascade_mode,
    )
    result = asyncio.run(generator.run(lesson_request(statements[args.enonce])))
    folder = args.sortie / (args.modele if duo else "-".join(names))
    name = file_name(args.enonce)
    plan = result.plan if isinstance(result, DuoResult) else ""
    save_lesson(folder, name, result.scenario, plan)
    if result.scenario is not None:
        print(f"scenario: {folder / name}")
    if plan:
        print(f"plan: {folder / name.replace('.json', '.plan.md')}")
    for r in result.records:
        print(
            f"  {r.role} {r.model} {r.attempt}: {r.outcome}, in {r.input_tokens} / cache read "
            f"{r.cache_read_tokens} / cache write {r.cache_write_tokens} / out "
            f"{r.output_tokens}, {r.cost_usd:.5f} $, first token {r.ttft_s:.1f} s, "
            f"total {r.total_s:.1f} s"
        )
    print(
        f"{result.status}: {result.repairs} repair(s), escalated: {result.escalated}"
        f"{' (' + result.escalation_reason + ')' if result.escalated else ''}, "
        f"{result.cost_usd:.5f} $, {result.minutes:.2f} min of lesson, "
        f"{result.cost_per_minute:.5f} $/min, first step after {result.first_step_s:.1f} s, "
        f"total {result.total_s:.1f} s"
    )
    for e in result.report_errors if not result.ok else []:
        print(f"  error: {e}")
    return 0 if result.ok else 1


def _voice_for(args: argparse.Namespace, settings):
    """S11c, `comparer --fil --voix <name>`: the voice saying each lesson (fake with --simule;
    otherwise the voice's own provider, a real paid call)."""
    from app.providers.tts import build_tts, get_tts
    from app.providers.voices import get_voices
    from app.voice.journal import TtsJsonlJournal
    from app.voice.lesson import LessonVoice, VoiceCache

    spec = get_voices(settings).get(args.voix)
    if spec is None:
        raise SystemExit(f"--voix: unknown voice {args.voix!r} (api/config/voix.toml)")
    tts = build_tts(settings, "fake") if args.simule else get_tts(provider=spec.provider)
    cache = VoiceCache(args.sortie / "voix-cache")
    journal = TtsJsonlJournal(args.sortie / "voix-journal.jsonl")
    return lambda lesson: LessonVoice(spec, tts, cache, journal, lesson)


LECTURES_DIR = (
    Path(__file__).resolve().parents[3] / "docs" / "recette" / "entrees-locales" / "lectures"
)


async def _compare_reading(args: argparse.Namespace, settings) -> int:
    """S09, `comparer --fichier`: each file read by each model (ROLE_ESCALADE behind it).
    S10, `--lien`: a web page or a YouTube video the same way (the video summary is paid once,
    by ROLE_VIDEO, and counted in the first row of that video)."""
    from dataclasses import asdict

    from app.entree import links, video
    from app.entree.files import InputError, load
    from app.entree.reading import Reader, ReadingError
    from app.providers.registry import get_registry

    registry = get_registry(settings)
    budget = args.budget if args.budget is not None else settings.comparison_budget_usd
    backup = None if args.sans_escalade else registry.get(settings.role_escalade)
    default = recette.RECETTE_DIR / "comparaison"  # --sortie not given: the ignored folder
    out_dir = LECTURES_DIR if args.sortie == default else args.sortie
    out_dir.mkdir(parents=True, exist_ok=True)
    spent = 0.0
    rows = []
    rules = links.rules_of(settings)

    async def link_doc(link: str):
        """(document, records of the video summary, a note) of a link."""
        vid = video.video_id(link)
        if vid is None:  # S10b: any link
            opened = await links.open_target(link, settings)
            if opened.target.kind != "media":
                return await links.document_of(opened, settings), [], links.kind_of(opened.target)
            spec = registry.get(settings.role_video)
            got = await links.read_media_link(
                opened.target,
                settings,
                spec=spec,
                llm=_llm_for(args.simule)(spec),
                start=args.debut,
                end=args.fin,
                lesson="comparer-fichier",
            )
            note = f"{links.kind_of(opened.target)} {video.clock(got.summary.duration_s)}"
            note += f", {got.counted_minutes} min comptées"
            return got.doc, got.records, note + (" (cache)" if got.cached else "")
        if args.simule:  # no network at all in a simulated run
            title, duration = "Vidéo simulée", 20 * 60
        else:
            title, duration = await video.metadata(vid, settings.youtube_api_key)
        extract = video.extract_for(duration, args.debut, args.fin, rules)
        spec = registry.get(settings.role_video)
        got = await video.read_video(
            vid,
            extract,
            title=title,
            duration=duration,
            spec=spec,
            llm=_llm_for(args.simule)(spec),
            cache=video.VideoCache(Path(settings.video_cache_dir)),
            rules=rules,
            lesson=f"comparer-{vid}",
        )
        note = f"vidéo {video.clock(got.summary.duration_s)}, {got.counted_minutes} min comptées"
        return got.doc, got.records, note + (" (cache)" if got.cached else "")

    sources = [("fichier", f.strip()) for f in args.fichier.split(",") if f.strip()]
    sources += [("lien", f.strip()) for f in args.lien.split(",") if f.strip()]
    for kind, name in sources:
        path = Path(name) if kind == "fichier" else Path(re.sub(r"[^\w.-]+", "-", name)[-60:])
        before: list = []
        note = ""
        try:
            if kind == "fichier":
                doc = load(
                    path.read_bytes(),  # noqa: ASYNC240 - a CLI, one file at a time
                    max_bytes=settings.entree_taille_max_mo * 1024 * 1024,
                    max_pages=settings.entree_pages_max,
                    ask_pages=settings.entree_pages_demande,
                    pages=args.pages,
                    name=path.name,
                )
            else:
                doc, before, note = await link_doc(name)
        except (OSError, InputError) as err:
            print(f"{path.name}: {err}")
            rows.append((path.name, "-", "refusé", 0, 0, 0, 0.0, ""))
            continue
        for model in [m.strip() for m in args.modeles.split(",") if m.strip()]:
            if spent >= budget:
                print(f"budget reached ({spent:.4f} $ / {budget} $): stopped")
                break
            spec = registry.get(model)
            reader = Reader(spec, backup if backup and backup.name != spec.name else None)
            reader.llm_for = _llm_for(args.simule)
            try:
                result = await reader.read(doc, lesson=f"comparer-{path.stem}")
            except ReadingError as err:
                print(f"{path.name} / {model}: unreadable ({err})")
                continue
            result.records[:0] = before  # S10: the video summary, counted once
            before = []
            spent += result.cost_usd
            tokens_in = sum(
                r.input_tokens + r.cache_read_tokens + r.cache_write_tokens for r in result.records
            )
            tokens_out = sum(r.output_tokens for r in result.records)
            rows.append(
                (
                    path.name,
                    model,
                    f"{len(result.reading.exercises)} ex.",
                    len(doc.pages),
                    doc.images,
                    tokens_in,
                    result.cost_usd,
                    " ".join(
                        x
                        for x in (
                            "reprise" if result.retried else "",
                            f"escalade:{result.reason}" if result.escalated else "",
                            f"secours {result.reading.fallback}" if result.reading.fallback else "",
                            note,
                            f"couverture {result.reading.coverage:.0%}",
                        )
                        if x
                    ),
                )
            )
            (out_dir / f"{path.stem}-{model}.json").write_text(
                json.dumps(
                    {
                        "file": path.name,
                        "model": model,
                        "pages": [
                            {"number": p.number, "image": p.image is not None, "reason": p.reason}
                            for p in doc.pages
                        ],
                        "reading": result.reading.model_dump(),
                        "escalated": result.escalated,
                        "reason": result.reason,
                        "retried": result.retried,
                        # S10c: the raw answer of each reading call (the video summary: "")
                        "calls": [
                            asdict(r) | {"raw": raw}
                            for r, raw in zip(
                                result.records,
                                [""] * (len(result.records) - len(result.raws)) + result.raws,
                                strict=True,
                            )
                        ],
                        "tokens_out": tokens_out,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
    print("| Fichier | Modèle | Trouvé | Pages | Images | Jetons entrée | Coût ($) | Lecture |")
    print("|---|---|---|---|---|---|---|---|")
    for r in rows:
        print(
            "| " + " | ".join(str(x) if not isinstance(x, float) else f"{x:.5f}" for x in r) + " |"
        )
    print(f"total: {spent:.5f} $ ; lectures dans {out_dir}")
    return 0


def _comparer(args: argparse.Namespace) -> int:
    import asyncio

    from app.config import get_settings
    from app.generation.compare import compare
    from app.providers.registry import get_registry

    settings = get_settings()
    if args.fichier or args.lien:  # S09 / S10: the reading of a document or a link alone
        return asyncio.run(_compare_reading(args, settings))
    if args.fil:  # S08k2: lessons « au fil » with the simulated student
        from app.generation.fil_compare import compare_fil

        _, complete = asyncio.run(
            compare_fil(
                get_registry(settings),
                [n.strip() for n in args.modeles.split(",") if n.strip()],
                _nums(args.enonces),
                args.sortie,
                budget_usd=args.budget
                if args.budget is not None
                else settings.comparison_budget_usd,
                llm_for=_llm_for(args.simule),
                forced=False if args.sans_format_force else (True if args.format_force else None),
                alternate=args.alterner_format,
                max_repairs=settings.max_reprises,
                fallback=settings.role_escalade,
                voice_for=_voice_for(args, settings) if args.voix else None,
                pause_s=settings.voix_pause_s,
                step_pause_s=settings.voix_pause_etape_s,
            )
        )
        print(f"summary: {args.sortie / 'SYNTHESE-FIL.md'}" + ("" if complete else " (stopped)"))
        return 0 if complete else 2
    summaries, complete = asyncio.run(
        compare(
            get_registry(settings),
            [n.strip() for n in args.modeles.split(",") if n.strip()],
            _nums(args.enonces),
            args.sortie,
            budget_usd=args.budget if args.budget is not None else settings.comparison_budget_usd,
            llm_for=_llm_for(args.simule),
            max_repairs=settings.max_reprises,
            cascade_mode=settings.cascade_mode if settings.cascade_mode != "non" else "reprises",
        )
    )
    print(f"summary: {args.sortie / 'SYNTHESE.md'}" + ("" if complete else " (stopped)"))
    return 0 if complete else 2


def _rapport(args: argparse.Namespace) -> int:
    from app.generation.compare import Target, read_state, render_model_report, targets
    from app.providers.registry import get_registry

    folder: Path = args.dossier.resolve()
    registry = get_registry()
    name = folder.name
    known = name in registry.models or name in registry.cascades or name in registry.duos
    target = targets(registry, [name])[0] if known else Target(name, [])
    text = render_model_report(folder, target, read_state(folder))
    (folder / "RAPPORT.md").write_text(text, encoding="utf-8", newline="\n")
    print(f"report: {folder / 'RAPPORT.md'}")
    return 0


PING_MODELS = {"anthropic": "haiku", "gemini": "gemini-flash-lite", "openrouter": "mistral-large"}


def _eval(args: argparse.Namespace) -> int:
    """I1: `eval interruptions`: the bench of the tutor's understanding (api/evaluations), each
    case through the production decision then graded, under a budget. `--simule`: no cost."""
    import asyncio

    from app.config import get_settings
    from app.providers.llm import get_llm
    from app.providers.registry import get_registry
    from evaluations import interruptions as bench

    settings = get_settings()
    registry = get_registry(settings)
    fixtures, cases = bench.load_fixtures(), bench.load_cases()
    wrong = bench.problems(cases, fixtures)
    if wrong:
        print("\n".join(wrong))
        return 1
    wanted = {w.strip() for w in args.cas.split(",") if w.strip()}
    if wanted:
        cases = [c for c in cases if c.id in wanted or c.categorie in wanted]
    # I4: the tutor measured: the model of the exchanges by default (haiku), or another one
    try:
        tutor = registry.get(args.tuteur or settings.role_echanges)
        judge = None if args.sans_juge else registry.get(args.juge)
    except KeyError as err:
        print(err.args[0])
        return 1
    estimated = bench.estimate(cases, fixtures, tutor, judge)
    print(
        f"{len(cases)} cas ; tuteur {tutor.name} ; juge {judge.name if judge else 'aucun'} ; "
        f"coût estimé {estimated:.3f} $ ; plafond {args.budget:.2f} $"
    )
    if args.estimer:
        return 0

    def provider(spec):
        return get_llm(provider="simule" if args.simule else spec.provider)

    def shown(r) -> None:
        score = "—" if r.score is None else f"{r.score:.0f}"
        print(f"{r.id:22} {r.verdict:12} juge {score:>3}  {'; '.join(r.det_failures)[:90]}")

    report = asyncio.run(
        bench.run(
            cases,
            fixtures,
            tutor=tutor,
            tutor_llm=provider(tutor),
            judge=judge,
            judge_llm=provider(judge) if judge else None,
            budget_usd=args.budget,
            on_case=shown,
        )
    )
    out_dir = args.sortie or Path(__file__).resolve().parents[3] / "docs" / "retours" / "I1"
    out_dir.mkdir(parents=True, exist_ok=True)
    label = args.etiquette + ("-simule" if args.simule else "")
    (out_dir / f"mesure-{label}.json").write_text(
        json.dumps(report.to_json(), ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )
    text = report.to_markdown(label)
    (out_dir / f"mesure-{label}.md").write_text(text, encoding="utf-8")
    print(text.split("## Cas en échec")[0])
    paid = "simulée, 0 $ réel" if args.simule else "réelle"
    print(f"dépense ({paid}) : {report.spent_usd:.4f} $ ; rapport : {out_dir}")
    if report.stopped:
        print(f"arrêté avant la fin : {report.stopped}")
        return 2
    return 0


def _ping(args: argparse.Namespace) -> int:
    import asyncio

    from app.providers.llm import LLMMessage, get_llm, request_for
    from app.providers.registry import cost, get_registry

    registry = get_registry()
    wanted = list(PING_MODELS) if args.fournisseur == "tous" else [args.fournisseur]
    failed = 0
    for provider in wanted:
        spec = registry.get(PING_MODELS[provider])
        request = request_for(spec, "", [LLMMessage("user", "Réponds seulement : ok")], json=False)
        request = type(request)(**{**request.__dict__, "max_tokens": 64, "cache_system": False})
        try:
            response = asyncio.run(get_llm(provider=provider).complete(request))
        except Exception as err:  # noqa: BLE001
            failed += 1
            print(f"{provider} ({spec.id}): ERROR {type(err).__name__}: {err}")
            continue
        print(
            f"{provider} ({spec.id}): ok, answer {response.text.strip()[:40]!r}, "
            f"{response.usage.prompt_tokens} in / {response.usage.output_tokens} out, "
            f"{cost(spec, response.usage):.6f} $, {response.total_s:.1f} s"
        )
    return 1 if failed else 0


def _contenu(args: argparse.Namespace) -> int:
    """Q2: the content bench (app/generation/banc_contenu.py)."""
    import asyncio

    from app.generation import banc_contenu as bc

    statements = bc.chosen(bc.read_statements(args.enonces), args.seulement)
    if args.eleve == "erreurs" and not args.seulement:  # Q4: the 8 statements of the file
        ids = bc.error_ids()
        statements = [s for s in statements if s.id in ids]
    if not statements:
        print(f"aucun énoncé lu dans {bc.resolve(args.enonces)}", file=sys.stderr)
        return 1
    if args.sortie:
        out = bc.resolve(args.sortie)
    elif args.dossier:  # Q3: a folder name under docs/recette/contenu/ (two runs side by side)
        try:
            out = bc.folder(args.dossier)
        except ValueError as err:
            print(err, file=sys.stderr)
            return 1
    elif args.modele:  # M1: visuel-<modele>-<date>
        out = bc.out_for_model(args.modele)
    else:
        out = bc.default_out()
    estimate = bc.MODEL_ESTIMATES.get(args.modele, bc.ESTIMATE_USD)
    if args.modele:
        print(f"modèle du scénario et de l'escalade pour ce banc : {args.modele}")
    print(
        f"{len(statements)} leçon(s), {'modèle réel (payant)' if args.reel else 'modèles simulés'}"
        f" ; coût estimé ≈ {estimate:.3f} $ par leçon, ≈ "
        f"{estimate * len(statements):.2f} $ en tout"
        + (
            f" (plafond {args.budget:.2f} $)"
            if args.reel
            else " (simulé : aucun appel, coûts estimés pour la forme)"
        )
    )
    if args.eleve == "erreurs":
        print("élève simulé : faux à la 1re et à la 3e question (indice 1, puis juste)")
    complete = asyncio.run(
        bc.run(
            statements,
            out,
            _llm_for(not args.reel),
            budget_usd=args.budget,
            estimate_usd=estimate,
            student=args.eleve,
            model=args.modele,
        )
    )
    print(f"synthèse : {out / bc.SUMMARY_FILE}" + ("" if complete else " (arrêté)"))
    return 0 if complete else 2


def _exporter(args: argparse.Namespace) -> int:
    """O1: the lessons played, one readable file each (app/generation/scripts.py). No call to
    a model: the database is read, nothing else."""
    import asyncio

    from app.config import get_settings
    from app.generation import banc_contenu as bc
    from app.generation import scripts

    if not get_settings().database_url:
        print(
            "DATABASE_URL est vide : les leçons jouées sont gardées dans la base "
            "(`docker compose up`, puis relancer la commande).",
            file=sys.stderr,
        )
        return 1
    out = bc.resolve(args.dossier) if args.dossier else scripts.OUT_DIR
    try:
        lessons = asyncio.run(scripts.load(args.lecon, args.dernieres))
    except Exception as err:  # the database is down or unreachable: said in one line
        print(f"base illisible : {type(err).__name__}: {str(err)[:200]}", file=sys.stderr)
        return 1
    if not lessons:
        which = f"la leçon {args.lecon}" if args.lecon else "aucune leçon"
        print(
            f"{which} : rien dans la base (une leçon y reste 24 h après sa dernière activité).",
            file=sys.stderr,
        )
        return 1
    for path in scripts.export(lessons, out, zipped=args.zip):
        print(path)
    return 0


def _mails(args: argparse.Namespace) -> int:
    """A1: the preview of the e-mails to the students (nothing sent, no database read)."""
    from app.config import get_settings
    from app.emails import apercu

    if not args.apercu and not args.bandeaux:
        print(
            "Ajoute --apercu (les e-mails en HTML) ou --bandeaux (leurs images).", file=sys.stderr
        )
        return 1
    from app.emails import bandeaux

    if args.bandeaux:
        for path in bandeaux.write():
            print(path)
    if not args.apercu:
        return 0
    settings = get_settings()
    out = args.dossier or apercu.OUT_DIR
    for path in apercu.write(out, apercu.SITE, settings.temps_offert_min):
        print(path)
    return 0


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")  # French messages on the Windows console
    parser = argparse.ArgumentParser(prog="python -m app.scenario.cli")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("valider", help="validate a scenario JSON file")
    check.add_argument("file", type=Path)
    check.add_argument("--no-fix", action="store_true", help="report without fixing")
    check.add_argument("--json", action="store_true", help="print the full JSON report")
    index = sub.add_parser("index", help="generated blocks of the scenario prompt")
    index.add_argument("--prompt", type=Path, default=prompt.PROMPT_FILE)
    mode = index.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="rewrite the blocks in the prompt")
    mode.add_argument("--check", action="store_true", help="exit 1 if the prompt is stale")
    index.add_argument("--taille", action="store_true", help="estimated size in tokens")
    run = sub.add_parser("recette", help="validate the acceptance scenarios, write the report")
    run.add_argument("--dir", type=Path, default=recette.SCENARIOS_DIR)
    run.add_argument("--captures", type=Path, default=recette.CAPTURES_DIR)
    run.add_argument("--out", type=Path, default=recette.REPORT_FILE)
    gen = sub.add_parser("generer", help="generate one lesson by the API")
    gen.add_argument("--enonce", type=int, required=True)
    gen.add_argument("--modele", default="haiku", help="a model, a cascade or a duo")
    gen.add_argument("--cascade", default="", help="models in order, e.g. haiku,sonnet")
    gen.add_argument("--simule", action="store_true", help="simulated model, no API call")
    gen.add_argument("--sortie", type=Path, default=recette.RECETTE_DIR / "generation")
    cmp_ = sub.add_parser("comparer", help="compare models on the acceptance statements")
    cmp_.add_argument("--modeles", required=True, help="e.g. haiku,cascade,duo,duo-opus")
    cmp_.add_argument("--enonces", default="tous", help="e.g. 01,02,05 (default: all)")
    cmp_.add_argument("--budget", type=float, default=None, help="dollars (default: .env)")
    cmp_.add_argument("--sortie", type=Path, default=recette.RECETTE_DIR / "comparaison")
    cmp_.add_argument("--simule", action="store_true", help="simulated models, no API call")
    cmp_.add_argument("--fil", action="store_true", help="lessons « au fil », simulated student")
    cmp_.add_argument(
        "--fichier", default="", help="S09: read these photos / PDF (comma separated)"
    )
    cmp_.add_argument("--pages", default="", help="--fichier: the pages of a long PDF, e.g. 5-8")
    cmp_.add_argument(
        "--lien", default="", help="S10: read these web pages / YouTube videos (comma separated)"
    )
    cmp_.add_argument("--debut", default="", help="--lien: start of a video extract, e.g. 10:00")
    cmp_.add_argument("--fin", default="", help="--lien: end of a video extract, e.g. 40:00")
    cmp_.add_argument(
        "--sans-escalade", action="store_true", help="--fichier: no second reading by ROLE_ESCALADE"
    )
    cmp_.add_argument(
        "--sans-format-force", action="store_true", help="--fil without the forced format"
    )
    cmp_.add_argument(
        "--format-force", action="store_true", help="--fil with the forced format (S08m: off)"
    )
    cmp_.add_argument(
        "--voix", default="", help="--fil: each lesson also said by this voice (S11c, real cost)"
    )
    cmp_.add_argument(
        "--alterner-format",
        action="store_true",
        help="--fil: forced format on the 1st, 3rd... statements, none on the others (S08l)",
    )
    rap = sub.add_parser("rapport", help="report of one compared model (with its captures)")
    rap.add_argument("--dossier", type=Path, required=True)
    ping = sub.add_parser("ping", help="check the API keys with a few tokens")
    ping.add_argument(
        "--fournisseur", default="tous", choices=["anthropic", "gemini", "openrouter", "tous"]
    )
    ev = sub.add_parser("eval", help="evaluation benches (I1)").add_subparsers(
        dest="eval_command", required=True
    )
    bench = ev.add_parser("interruptions", help="the tutor's understanding of an intervention")
    bench.add_argument("--budget", type=float, default=0.30, help="dollars, never exceeded")
    bench.add_argument("--simule", action="store_true", help="simulated models, no API call")
    bench.add_argument("--sans-juge", action="store_true", help="deterministic layer only")
    bench.add_argument("--juge", default="sonnet-bas", help="model of the judge (registry)")
    bench.add_argument(
        "--tuteur", default="", help="model of the tutor (registry; default: ROLE_ECHANGES)"
    )
    bench.add_argument("--cas", default="", help="ids or categories, comma-separated")
    bench.add_argument("--etiquette", default="depart", help="name of the measure (file)")
    bench.add_argument("--sortie", type=Path, default=None, help="default: docs/retours/I1")
    bench.add_argument("--estimer", action="store_true", help="print the estimate, no call")
    content = sub.add_parser("contenu", help="Q2: whole lessons to be read (content bench)")
    content.add_argument("--enonces", type=Path, default=Path("docs/recette/contenu/ENONCES-Q2.md"))
    content.add_argument("--reel", action="store_true", help="the real model (paid)")
    content.add_argument("--budget", type=float, default=2.0, help="dollars, never exceeded")
    content.add_argument("--seulement", default="", help="ids or starts of ids, comma separated")
    content.add_argument("--sortie", type=Path, default=None, help="default: q2-<date>")
    content.add_argument(
        "--dossier", default="", help="Q3: folder name under docs/recette/contenu/"
    )
    content.add_argument(
        "--eleve",
        choices=("juste", "erreurs"),
        default="juste",
        help="Q4: « erreurs », a student who errs (the 8 lessons of ELEVE-ERREURS.md)",
    )
    content.add_argument(
        "--modele",
        choices=("", "haiku", "sonnet", "opus"),
        default="",
        help="M1: the model of the scenario and the escalation, this bench only",
    )
    exp = sub.add_parser("exporter", help="O1: the lessons played, as scripts to be read")
    exp.add_argument("--lecon", default="", help="the id of one lesson (default: the latest)")
    exp.add_argument("--dernieres", type=int, default=5, help="how many of the latest lessons")
    exp.add_argument("--dossier", type=Path, default=None, help="default: docs/recette/scripts")
    exp.add_argument("--zip", action="store_true", help="one zip of the files and the captures")
    mails = sub.add_parser("mails", help="A1: the e-mails to the students")
    mails.add_argument(
        "--apercu", action="store_true", help="write each e-mail as HTML in docs/recette/mails/"
    )
    mails.add_argument(
        "--bandeaux", action="store_true", help="draw the banners again in web/public/mails/"
    )
    mails.add_argument("--dossier", type=Path, default=None, help="default: docs/recette/mails")
    from app.voice import cli as voice_cli

    voice_cli.add_parser(sub)
    args = parser.parse_args(argv)
    commands = {
        "voix": voice_cli.run,
        "eval": _eval,
        "valider": _valider,
        "index": _index,
        "recette": _recette,
        "generer": _generer,
        "comparer": _comparer,
        "contenu": _contenu,
        "exporter": _exporter,
        "mails": _mails,
        "ping": _ping,
        "rapport": _rapport,
    }
    return commands[args.command](args)


if __name__ == "__main__":
    sys.exit(main())
