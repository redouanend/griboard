"""O1: the lessons played, exported as scripts to be read (one Markdown file per lesson).

`uv run python -m app.scenario.cli exporter [--lecon <id>] [--dernieres N] [--dossier X] [--zip]`

Redouane plays real lessons, exports each one and sends the file in the chat, where it is
compared with what the tutor should have done. Nothing is called: the command only reads what
the API already kept in the database:
- `lesson_states` (R20, `durable.py`): the header and its plan, the steps sent, what the student
  did (answers, verdicts, interventions, direct orders), the times of the start, the waits of
  the player; kept 24 h after the last activity of the lesson;
- `llm_calls` (the journal): each call, its model, its cost, what the code refused and why.

A file holds no personal data: the first name (the greeting, the display name of the account)
is replaced by « l'élève », e-mail addresses and anything that looks like a key are masked. The
same state always gives the same file (no date of export, no random order).
"""

from __future__ import annotations

import json
import re
import unicodedata
import zipfile
from dataclasses import dataclass, field, fields
from datetime import datetime
from pathlib import Path
from typing import Any

from app.generation.banc_contenu import _short, action_line, expected
from app.generation.journal import CallRecord
from app.replay import name_pattern
from app.scenario import recette
from app.scenario.titres import unprefixed

OUT_DIR = recette.RECETTE_DIR / "scripts"
CAPTURES = "captures"  # board captures dropped by hand in <folder>/captures/ join the zip
ZIP_NAME = "scripts-griboard.zip"
IMAGES = (".png", ".jpg", ".jpeg", ".webp")
STUDENT = "l'élève"
LONG_WAIT_MS = 1000  # a wait « Je prépare la suite » worth a line

_WRITES = ("draw", "section", "annotate", "reveal")
_MOVES = ("animate", "set", "clock")
_MODES = {"exercise": "Mon exercice", "notion": "Une notion", "exam": "Mon examen"}
_FIL = {"interactif": "Je participe", "expose": "J'écoute"}
_SOURCES = {
    "eleve": "dit par l'élève",
    "enonce": "lu dans l'énoncé",
    "modele": "trouvé par le modèle",
    "devine": "deviné par le code",
    "defaut": "niveau par défaut",
}
_VERDICTS = {
    "juste": "juste",
    "presque": "presque juste",
    "faux": "fausse",
    "hors_sujet": "hors sujet",
}
_rx = re.compile  # a regular expression (never Python evaluation)
_GREETING = _rx(r"^Bonjour\s+([^!]{2,40}?)\s*!")
# anything that looks like a secret or an address: masked whatever wrote it
_SECRETS = (
    (_rx(r"\b(?:sk|pk|rk)[-_](?:ant[-_]|live[-_]|test[-_]|proj[-_])?[\w-]{16,}"), "[clé]"),
    (_rx(r"\b(?:whsec|ghp|gho|xox[abp])[-_][\w-]{16,}"), "[clé]"),
    (_rx(r"\bAIza[\w-]{20,}"), "[clé]"),
    (_rx(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b"), "[e-mail]"),
)


@dataclass
class Kept:
    """One lesson as the database keeps it."""

    id: str
    data: dict[str, Any]  # `durable.snapshot`
    records: list[CallRecord] = field(default_factory=list)
    updated: datetime | None = None
    names: list[str] = field(default_factory=list)  # names of the account, never written
    # BETA1: the remarks written during the lesson (`beta_remarks`): step, beat, part, at_s,
    # text, browser, screen; placed where they were written
    remarks: list[dict[str, Any]] = field(default_factory=list)

    @property
    def session(self) -> dict[str, Any]:
        return self.data.get("session") or {}

    @property
    def meta(self) -> dict[str, Any]:
        return self.data.get("meta") or {}


# --- no personal data --------------------------------------------------------------------------


def _fold(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    ).casefold()


def names_of(kept: Kept) -> list[str]:
    """The first name said by the greeting and the words of the account's display name."""
    names = [w for n in kept.names for w in re.split(r"[\s,]+", n or "")]
    hello = (kept.meta.get("hello") or {}).get("hello") or ""
    if m := _GREETING.match(str(hello)):
        names += [m.group(1), *m.group(1).split()]
    return [n for n in names if len(n.strip()) >= 2]


def anonymous(text: str, names: list[str]) -> str:
    """`text` with each name replaced by « l'élève », keys and e-mail addresses masked."""
    pattern = name_pattern(names)
    if pattern:
        folded = _fold(text)
        if len(folded) != len(text):  # a ligature or a combined letter: matched on the text
            folded = text
        out, last = [], 0
        for m in re.finditer(pattern, folded):
            out += [text[last : m.start()], STUDENT]
            last = m.end()
        text = "".join([*out, text[last:]])
    for rx, mask in _SECRETS:
        text = rx.sub(mask, text)
    return text


# --- the pieces of the file --------------------------------------------------------------------


def _quote(text: Any, n: int = 600) -> str:
    return f"« {_short(text, n)} »"


def _s(value: Any) -> str:
    return f"{float(value):.1f} s".replace(".", ",")


def _ms(value: Any) -> str:
    return _s(float(value) / 1000)


def _usd(value: float) -> str:
    return f"{value:.4f} $".replace(".", ",")


def _all_steps(kept: Kept) -> list[tuple[dict, bool]]:
    """The steps in order, each with « committed »: the steps sent to the browser after the
    last one committed (written ahead, maybe never played) come last, following their chain."""
    steps = [(s, True) for s in kept.session.get("steps") or []]
    known = {s.get("id") for s, _ in steps}
    sent = {w.get("after"): w.get("step") or {} for w in kept.data.get("written") or []}
    after = steps[-1][0].get("id") if steps else None
    while after in sent:
        step = sent.pop(after)
        if step.get("id") in known:
            break
        steps.append((step, False))
        known.add(step.get("id"))
        after = step.get("id")
    return steps


def _models(records: list[CallRecord]) -> str:
    counts: dict[str, int] = {}
    for r in records:
        counts[r.model] = counts.get(r.model, 0) + 1
    return ", ".join(f"{m} ({n} appel{'s' if n > 1 else ''})" for m, n in counts.items())


def _played_s(kept: Kept) -> float | None:
    """From the first call to the last activity kept (None: not known)."""
    starts = sorted(r.created_at for r in kept.records if r.created_at)
    if not starts or kept.updated is None:
        return None
    try:
        first = datetime.fromisoformat(starts[0])
    except ValueError:
        return None
    last = kept.updated
    if (first.tzinfo is None) != (last.tzinfo is None):
        first, last = first.replace(tzinfo=None), last.replace(tzinfo=None)
    return max(0.0, (last - first).total_seconds())


def _head(kept: Kept) -> list[str]:
    s, header = kept.session, kept.session.get("header") or {}
    request = s.get("request") or {}
    plan = header.get("plan") or []
    tutor = (kept.meta.get("tutor") or {}).get("name") or "–"
    voice = kept.meta.get("voix") or "–"
    spoken = "voix active" if kept.meta.get("voix_active") else "voix coupée"
    source = _SOURCES.get(s.get("niveau_source") or "", s.get("niveau_source") or "source inconnue")
    asked = f" ; demandé : {request['level']}" if request.get("level") else ""
    planned = sum(float(p.get("dur") or 0) for p in plan)
    played = _played_s(kept)
    cost = sum(r.cost_usd for r in kept.records)
    talks = sum(float(i.get("cost_usd") or 0) for i in s.get("interventions") or [])
    out = [
        f"# {header.get('title') or '(leçon sans plan)'}",
        "",
        f"- **Leçon** : `{kept.id}`"
        + (f", dernière activité le {kept.updated:%d/%m/%Y à %H h %M}" if kept.updated else ""),
        f"- **Énoncé** : {_short(request.get('statement', ''), 1200)}",
        f"- **Mode** : {_MODES.get(request.get('mode', ''), request.get('mode', '–'))}, "
        f"{_FIL.get(s.get('mode', ''), s.get('mode', '–'))}"
        + (f", arrêts « {request['stops']} »" if request.get("mode") == "exercise" else ""),
        f"- **Niveau** : {header.get('niveau') or '–'} ({source}{asked})"
        + (f" ; longueur {header['length']}" if header.get("length") else ""),
        f"- **Tuteur** : {tutor} (voix {voice}, {spoken})",
        f"- **Modèle** : {_models(kept.records) or 'non connu (aucun appel au journal)'}",
        f"- **Durée** : {planned / 60:.1f} min prévues par le plan".replace(".", ",")
        + (f", {played / 60:.1f} min jouées".replace(".", ",") if played is not None else ""),
    ]
    if kept.records:
        out.append(
            f"- **Coût estimé** : {_usd(cost)} de texte"
            + (f" (dont {_usd(talks)} pour les interventions)" if talks else "")
        )
        refused = sum(1 for r in kept.records if r.outcome != "valide")
        out.append(f"- **Appels** : {len(kept.records)}, dont {refused} refusé(s) ou en erreur")
    else:
        out.append(f"- **Coût estimé** : non connu ; interventions : {_usd(talks)}")
        out.append("- **Appels** : non connu (aucun appel au journal)")
    if s.get("source", {}).get("title"):
        out.append(f"- **Document** : {_short(s['source']['title'], 120)}")
    if header.get("objectifs"):
        out.append("- **Objectifs** : " + " ; ".join(header["objectifs"]))
    if kept.remarks:  # BETA1
        out.append(f"- **Remarques de l'élève** : {len(kept.remarks)} ({REMARK} dans les étapes)")
    return out


def _plan(kept: Kept) -> list[str]:
    s, header = kept.session, kept.session.get("header") or {}
    out = ["", "## Plan (« Au programme »)", ""]
    numbering = s.get("numbering") or {}
    for i, p in enumerate(header.get("plan") or [], start=1):
        genre = f", question {p['genre']}" if p.get("genre") else ""
        raw = str(p.get("title", ""))
        shown = unprefixed(raw)  # R43: the programme shows its own numbers, never « 1) »
        written = f", titre écrit par le modèle : « {raw} »" if shown != raw else ""
        out.append(
            f"{numbering.get(p.get('id'), i)}. {shown} "
            f"({p.get('kind', '?')}, {float(p.get('dur') or 0):g} s{genre}{written}) "
            f"`{p.get('id')}`"
        )
    if s.get("plan_fit"):
        out += ["", f"Plan ajusté par le code : {s['plan_fit']}"]
    if s.get("replanned"):
        out += ["", f"Plan changé à la demande de l'élève ({s.get('plan_rev', 0)} fois)."]
    for title, ids in (s.get("programme") or [])[1:]:
        out.append(f"- Nouveau programme écrit au tableau : {title} ({', '.join(ids)})")
    return out


def _beat(n: int, beat: dict, indent: str = "") -> list[str]:
    out = [f"{indent}{n}. **Dit** : {_quote(beat.get('say', ''))}"]
    for act in beat.get("do") or []:
        do = act.get("do", "?")
        name = "Écrit" if do in _WRITES else "Animation" if do in _MOVES else "Geste"
        out.append(f"{indent}   - {name} : {action_line(act)}")
    return out


REMARK = "📝 Remarque de l'élève"


def _remark(r: dict, indent: str = "") -> str:
    """BETA1: one remark of the student, where it was written (the text is a datum)."""
    from app.accounts.remarques import moment_label

    about = [
        f"à {moment_label(r['at_s'])}" if isinstance(r.get("at_s"), int | float) else "",
        r.get("browser") or "",
        r.get("screen") or "",
    ]
    extra = ", ".join(x for x in about if x)
    said = _quote(r.get("text", ""), 2000)
    return f"{indent}- {REMARK}" + (f" ({extra})" if extra else "") + f" : {said}"


def _in_beat(r: dict) -> int | None:
    """The beat a remark was written in (None: the question, the solution, a passage)."""
    beat = r.get("beat")
    return beat if r.get("part") in ("", "beat") and isinstance(beat, int) else None


def _remarks_of(kept: Kept, step_id: str) -> list[dict]:
    rows = [r for r in kept.remarks if r.get("step") == step_id]
    return sorted(rows, key=lambda r: (r.get("at_s") is None, r.get("at_s") or 0, r.get("le", "")))


def _question(q: dict) -> list[str]:
    out = [
        "",
        f"**Question posée** ({q.get('genre') or 'genre trouvé par le code'}) : {q.get('ask', '')}",
    ]
    out += [f"   {i}. {c}" for i, c in enumerate(q.get("choices") or [], start=1)]
    out.append(f"- Réponse attendue : {expected(q)}")
    out += [f"- Indice {i} : {h}" for i, h in enumerate(q.get("hints") or [], start=1)]
    for e in q.get("erreurs") or []:
        if isinstance(e, dict):
            out.append("- Erreur typique : " + _short(" → ".join(str(v) for v in e.values()), 300))
    out.append("- Solution :")
    for n, beat in enumerate(q.get("solution") or [], start=1):
        out += _beat(n, beat, "  ")
    return out


def _verdict(verdict: Any, correct: Any = None) -> str:
    if verdict in _VERDICTS:
        return _VERDICTS[verdict]
    return {True: "juste", False: "fausse"}.get(correct, str(verdict or "non jugée"))


def _intervention(entry: dict) -> str:
    decision = entry.get("decision") or {}
    trace = entry.get("trace") or {}
    heard = trace.get("nettoye") or trace.get("transcription") or ""
    line = f"intervention ({entry.get('forme') or '?'}"
    line += f", chemin {entry['chemin']}" if entry.get("chemin") else ""
    line += ")"
    if heard:
        line += f" : l'élève dit {_quote(heard, 300)}"
    said = decision.get("reponse") or trace.get("annonce") or ""
    if said:
        line += f" ; le tuteur répond {_quote(said, 400)}"
    acts = [k for k in ("effacer_tout", "remettre", "sauter", "impossible") if decision.get(k)]
    acts += [f"revenir à l'étape {decision['revenir']}"] if decision.get("revenir") else []
    acts += [f"avancer de {decision['avancer']}"] if decision.get("avancer") else []
    acts += [f"suite : {entry['suite']}"] if entry.get("suite") else []
    if acts:
        line += " ; " + ", ".join(acts)
    times = entry.get("temps") or {}
    if isinstance(times.get("premiere_phrase"), int | float):
        line += f" ; 1er mot après {_ms(times['premiere_phrase'])}"
    elif entry.get("latency_s"):
        line += f" ; décision en {_s(entry['latency_s'])}"
    return line


def _student(kept: Kept, step_id: str) -> list[str]:
    """What the student did at this step, in the order kept."""
    s = kept.session
    out: list[str] = []
    answers = [a for a in s.get("answers") or [] if a.get("step") == step_id]
    judged = {a.get("text") for a in answers}
    for a in answers:
        line = f"réponse {_quote(a.get('text', ''), 200)} : {_verdict(a.get('verdict'))}"
        if a.get("relance"):
            line += f" ; le tuteur relance {_quote(a['relance'], 300)}"
        out.append(line)
    hints = 0
    for e in s.get("events") or []:
        if e.get("step") != step_id:
            continue
        kind = e.get("kind")
        if kind == "reponse":
            if e.get("text") not in judged:
                verdict = _verdict(e.get("verdict"), e.get("correct"))
                out.append(f"réponse {_quote(e.get('text', ''), 200)} : {verdict}")
        elif kind == "indice":
            hints += 1
            out.append(f"indice {hints} vu")
        elif kind == "ne_sais_pas":
            out.append("« Je ne sais pas »")
        elif kind == "solution":
            out.append("solution montrée")
        elif kind == "intervention":
            out.append(
                f"demande {_quote(e.get('text', ''), 300)} ; le tuteur répond "
                f"{_quote(e.get('reply', ''), 400)}"
            )
        else:
            out.append(f"question posée {_quote(e.get('text', ''), 300)}")
    for i in s.get("interventions") or []:
        if i.get("step") == step_id:
            out.append("« Explique-moi autrement »" if i.get("forme") == "autrement" else "")
            out[-1] = out[-1] or _intervention(i)
    for o in s.get("orders") or []:
        if o.get("step") == step_id:
            extra = " (impossible)" if o.get("impossible") else ""
            extra += f" → étape {o['revenir']}" if o.get("revenir") else ""
            out.append(f"ordre direct « {o.get('ordre')} »{extra}, sans appel au modèle")
    skipped = s.get("skipped")
    if skipped and skipped[0] == step_id:
        out.append(f"étape passée par l'élève après le temps {int(skipped[1]) + 1}")
    return out


def _code(kept: Kept, step_id: str) -> list[str]:
    """What the code corrected or refused for this step (`""`: the start)."""
    out: list[str] = []
    for r in kept.records:
        if r.step != step_id:
            continue
        messages = [m for m in r.error_messages if not m.startswith("dropped: ")]
        dropped = [*r.dropped, *(m[9:] for m in r.error_messages if m.startswith("dropped: "))]
        if r.outcome != "valide":
            why = " | ".join(messages) or r.error_types or r.escalation_reason or "sans message"
            out.append(f"refus ({r.attempt}, {r.model}, {r.outcome}) : {_short(why, 500)}")
        elif messages:
            out.append(f"signalé ({r.attempt}) : {_short(' | '.join(messages), 500)}")
        if r.outcome == "valide" and r.fixes:
            out.append(f"réparé par le code ({r.attempt}) : {r.fixes} correction(s)")
        out += [f"retiré par le code : {_short(d, 300)}" for d in dropped]
    for i in kept.session.get("interventions") or []:
        if step_id and i.get("step") == step_id and i.get("controles"):
            causes = " | ".join(str(c) for c in i["controles"])
            out.append(f"décision d'intervention refusée ou redemandée : {_short(causes, 400)}")
    return out


def _step(kept: Kept, n: int, step: dict, committed: bool) -> list[str]:
    s = kept.session
    plan = {p.get("id"): p for p in (s.get("header") or {}).get("plan") or []}
    sid = step.get("id", "")
    origin = (s.get("origin") or {}).get(sid)
    title = (plan.get(sid) or {}).get("title")
    if not title:
        title = f"réponse au tableau (pendant `{origin}`)" if origin else sid
    out = ["", f"## Étape {n} : {title} `{sid}` ({step.get('kind', '?')})", ""]
    if not committed:
        out += ["_Étape envoyée au navigateur, pas encore confirmée comme jouée._", ""]
    remarks = _remarks_of(kept, sid)
    beats = step.get("beats") or []
    for i, beat in enumerate(beats, start=1):
        out += _beat(i, beat)
        out += [_remark(r, "   ") for r in remarks if _in_beat(r) == i - 1]
    placed = [r for r in remarks if _in_beat(r) in range(len(beats))]
    if step.get("word"):
        w = step["word"]
        out += ["", f"Mot nouveau : **{w.get('term')}** : {w.get('definition')}"]
    if step.get("question"):
        out += _question(step["question"])
    rest = [r for r in remarks if r not in placed]
    if rest:  # during the question, its solution, the passage, or a beat unknown
        out += ["", *(_remark(r) for r in rest)]
    did = _student(kept, sid)
    if did:
        out += ["", "**Ce que l'élève a fait** :", *(f"- {line}" for line in did)]
    code = _code(kept, sid)
    if code:
        out += ["", "**Ce que le code a corrigé ou refusé** :", *(f"- {line}" for line in code)]
    return out


def _start(kept: Kept) -> list[str]:
    out = _code(kept, "")
    out += [
        f"en-tête réparé par le code : {_short(f, 300)}"
        for f in kept.session.get("header_fixes") or []
    ]
    if not out:
        return []
    return ["", "## Départ : ce que le code a corrigé ou refusé", "", *(f"- {x}" for x in out)]


def _delays(kept: Kept) -> list[str]:
    s = kept.session
    out = ["", "## Délais", ""]
    times = s.get("start_times") or {}
    if times.get("first_step_s") is not None:
        line = f"- 1er mot du tableau : {_s(times['first_step_s'])} après le clic"
        if times.get("first_step_generation_s") is not None:
            line += f" ({_s(times['first_step_generation_s'])} de génération"
            if times.get("browser_delay_s"):
                line += f", {_s(times['browser_delay_s'])} dans le navigateur"
            line += ")"
        out.append(line)
    elif s.get("start_s") is not None:
        out.append(f"- Étape 1 prête : {_s(s['start_s'])} après l'envoi du 1er appel")
    for call in s.get("start_calls") or []:
        parts = [f"{k[:-2]} {_s(v)}" for k, v in call.items() if k.endswith("_s") and v is not None]
        if parts:
            out.append(f"- Appel du départ « {call.get('appel', '?')} » : " + ", ".join(parts))
    notion = s.get("plan_notion") or {}
    if notion:
        used = "utilisé" if notion.get("utilise") else "non utilisé"
        out.append(f"- Plan de la notion ({notion.get('modele', '?')}) : {used}")
    waits = [w for w in (s.get("fluidity") or {}).get("attentes") or [] if w.get("kind") == "etape"]
    if waits:
        long = [int(w["ms"]) for w in waits if int(w.get("ms") or 0) >= LONG_WAIT_MS]
        out.append(
            f"- Attentes « Je prépare la suite » : {len(long)} de plus de 1 s sur "
            f"{len(waits)} passages d'étape"
            + (" (" + ", ".join(_ms(ms) for ms in long) + ")" if long else "")
        )
        gaps = [w for w in s["fluidity"]["attentes"] if w.get("kind") == "temps"]
        slow = [int(w["ms"]) for w in gaps if int(w.get("ms") or 0) >= LONG_WAIT_MS]
        if slow:
            out.append(f"- Blancs de plus de 1 s entre deux temps : {len(slow)}")
        if s["fluidity"].get("gels"):
            out.append(
                f"- Gels de la page : {s['fluidity']['gels']} "
                f"(le pire : {_ms(s['fluidity'].get('pire_gel_ms') or 0)})"
            )
    else:
        out.append(
            "- Attentes « Je prépare la suite » : non mesurées (rapport du navigateur absent)"
        )
    first = [
        float(i["temps"]["premiere_phrase"])
        for i in s.get("interventions") or []
        if isinstance((i.get("temps") or {}).get("premiere_phrase"), int | float)
    ]
    if first:
        out.append(
            f"- Interventions : 1er mot de la réponse après {_ms(sum(first) / len(first))} en "
            f"moyenne ({len(first)} mesurée(s), la plus lente {_ms(max(first))})"
        )
    written = sorted(r.total_s for r in kept.records if r.step and r.outcome == "valide")
    if written:
        out.append(
            f"- Écriture d'une étape par le modèle : {_s(written[len(written) // 2])} (médiane), "
            f"{_s(written[-1])} (la plus longue)"
        )
    return out


def _annex(kept: Kept) -> list[str]:
    """The raw scenario, folded: the header on one line, then one line per step."""

    def line(value: Any) -> str:
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))

    return [
        "",
        "## Annexe",
        "",
        "<details>",
        "<summary>Scénario brut (JSON : l'en-tête, puis une ligne par étape)</summary>",
        "",
        "```json",
        line(kept.session.get("header")),
        *(line(s) for s, _ in _all_steps(kept)),
        "```",
        "",
        "</details>",
    ]


def script_markdown(kept: Kept) -> str:
    """The whole file of one lesson."""
    out = _head(kept) + _plan(kept) + _start(kept)
    steps = _all_steps(kept)
    for n, (step, committed) in enumerate(steps, start=1):
        out += _step(kept, n, step, committed)
    placed = {s.get("id") for s, _ in steps}
    late = [i for i in kept.session.get("interventions") or [] if i.get("step") not in placed]
    lost = [r for r in kept.remarks if r.get("step") not in placed]  # BETA1
    lost.sort(key=lambda r: (r.get("at_s") is None, r.get("at_s") or 0, r.get("le", "")))
    if late or lost:
        out += ["", "## Hors étape", ""]
        for i in late:
            line = (
                "« Explique-moi autrement »" if i.get("forme") == "autrement" else _intervention(i)
            )
            out.append(f"- {line}")
        out += [_remark(r) + (f" (étape `{r['step']}`)" if r.get("step") else "") for r in lost]
    out += _delays(kept) + _annex(kept)
    return anonymous("\n".join(out) + "\n", names_of(kept))


def slug(title: str, n: int = 48) -> str:
    """A title as a piece of a file name: plain letters, digits and hyphens."""
    plain = re.sub(r"[^a-z0-9]+", "-", _fold(title)).strip("-")
    return plain[:n].strip("-") or "lecon"


def file_name(kept: Kept) -> str:
    title = (kept.session.get("header") or {}).get("title") or "lecon"
    title = anonymous(str(title), names_of(kept))
    day = f"{kept.updated:%Y-%m-%d}" if kept.updated else "sans-date"
    lesson = re.sub(r"[^A-Za-z0-9_-]", "", kept.id)[:40] or "lecon"
    return f"{day}-{lesson}-{slug(title)}.md"


def export(lessons: list[Kept], out: Path, zipped: bool = False) -> list[Path]:
    """One file per lesson in `out`; `zipped`: one more file, the zip of these files and of
    the board captures found in `out/captures/`. Returns the files written."""
    out.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for kept in lessons:
        path = out / file_name(kept)
        path.write_text(script_markdown(kept), encoding="utf-8", newline="\n")
        written.append(path)
    if zipped and written:
        shots = out / CAPTURES
        images = (
            sorted(p for p in shots.iterdir() if p.is_file() and p.suffix.lower() in IMAGES)
            if shots.is_dir()
            else []
        )
        target = out / ZIP_NAME
        with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
            for path in written:
                z.write(path, path.name)
            for path in images:
                z.write(path, f"{CAPTURES}/{path.name}")
        written.append(target)
    return written


# --- the database ------------------------------------------------------------------------------


def _record(row: Any) -> CallRecord:
    values = {f.name: getattr(row, f.name) for f in fields(CallRecord) if hasattr(row, f.name)}
    values["created_at"] = row.created_at.isoformat() if row.created_at else ""
    values["error_messages"] = list(row.error_messages or [])
    return CallRecord(**values)


def kept_of(lesson: str, content: str, updated: datetime | None = None) -> Kept | None:
    """A row of `lesson_states` read (None: unreadable)."""
    try:
        data = json.loads(content)
    except ValueError:
        return None
    if not isinstance(data, dict) or not isinstance(data.get("session"), dict):
        return None
    return Kept(lesson, data, updated=updated)


def remark_row(r: Any) -> dict[str, Any]:
    """BETA1: a row of `beta_remarks` as the export places it."""
    return {
        "step": r.step,
        "beat": r.beat,
        "part": r.part,
        "at_s": r.at_s,
        "text": r.text,
        "browser": r.browser,
        "screen": r.screen,
        "le": r.created_at.isoformat() if r.created_at else "",
    }


async def remarks_of(db: Any, lesson: str) -> list[dict[str, Any]]:
    from sqlalchemy import select

    from app.accounts.models import BetaRemark

    query = select(BetaRemark).where(BetaRemark.lesson == lesson)
    rows = (await db.execute(query.order_by(BetaRemark.created_at, BetaRemark.id))).scalars()
    return [remark_row(r) for r in rows]


async def load(lesson: str = "", last: int = 5) -> list[Kept]:
    """The lesson `lesson`, or the `last` latest ones (the most recent first), with their calls.
    Read only: nothing is written, nothing is purged."""
    from sqlalchemy import select

    from app.accounts.models import LessonState, Student
    from app.db import get_sessionmaker
    from app.generation.journal import LlmCall

    out: list[Kept] = []
    async with get_sessionmaker()() as db:
        query = select(LessonState).order_by(LessonState.updated_at.desc(), LessonState.id)
        query = query.where(LessonState.id == lesson) if lesson else query.limit(max(1, last))
        for row in (await db.execute(query)).scalars():
            kept = kept_of(row.id, row.content, row.updated_at)
            if kept is None:
                continue
            if row.student_id:
                student = await db.get(Student, row.student_id)
                if student is not None and student.display_name:
                    kept.names.append(student.display_name)
            calls = select(LlmCall).where(LlmCall.lesson == row.id).order_by(LlmCall.id)
            kept.records = [_record(r) for r in (await db.execute(calls)).scalars()]
            kept.remarks = await remarks_of(db, row.id)  # BETA1
            out.append(kept)
    return out
