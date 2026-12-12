"""Q1: one trace per oral intervention, and where a miss comes from.

The browser sends one record at the end of each oral intervention (POST
/generation/fil/{id}/intervention/trace): what it heard (the final transcript, the text cleaned,
the last provisional one, an echo filtered), the board before and after (ids visible, step, time
in the step), the sentence said and the times. The API joins what only it knows (the path
followed, the decision's JSON, the checks that refused it) from the intervention or the direct
order of the same turn.

A miss is put in one of 4 stages by simple rules (`classify`):
- « entendre »: the final transcript very different from the provisional one, or an echo filtered;
- « comprendre »: the decision asked again, or « remets » (an undo) within 10 s of an action;
- « exécuter »: the board after does not match the JSON (an element still there, another step);
- « annoncer »: a decision refused by a coherence check of an announcement.

The student's words stay in memory (`/cout`, `/generation/fil/{id}/traces` out of production):
the journal line holds the path, the stages and the times, never his words.
"""

from __future__ import annotations

import re
import statistics
import unicodedata
from typing import Any

from pydantic import BaseModel, Field

STAGES = ("entendre", "comprendre", "executer", "annoncer")
UNDO_WINDOW_MS = 10_000  # « remets » this soon after an action: the action was not wanted
REPEAT_WINDOW_MS = 10_000  # the same sentence said again this soon: not understood
HEARD_APART = 0.5  # word error rate between the provisional and the final transcript
SAME_SENTENCE = 0.8  # word overlap of a sentence said again
_rx = re.compile  # a regular expression (never Python evaluation)
PATHS = ("direct", "haiku", "sonnet", "redemandee")

# the causes of `coherence.announced` (an announcement not carried, a wrong resume point)
_ANNOUNCE = (
    "annoncé",
    "annoncée",
    "montré sans",
    "montrer un élément absent",
    "absente du plan",
    "renvoi au tableau",
)
_ACTIONS = {"effacer_tout", "effacer", "annuler", "retablir", "etape", "precedente", "suivante"}
_UNDO_ORDERS = {"remettre"}
_NO = _rx(r"^(?:non|mais non|non non|pas ca|c est pas ca|arrete)\b")


class Board(BaseModel):
    """The board seen by the browser: the ids visible, the step played, the time in it (s)."""

    ids: list[str] = Field(default_factory=list, max_length=200)
    etape: str = Field(default="", max_length=40)
    temps: float = Field(default=0.0, ge=0, le=36_000)


class TraceBody(BaseModel):
    """Q1: the browser's part of the trace of one oral intervention."""

    tour: int | None = Field(default=None, ge=0, le=1_000_000)
    debut: int | None = Field(default=None, ge=0)  # wall clock (ms) of the end of the speech
    transcription: str = Field(default="", max_length=1000)  # the final transcript
    nettoye: str = Field(default="", max_length=1000)  # the text sent (cleaned, composed)
    provisoire: str = Field(default="", max_length=1000)  # the last provisional transcript
    echo: bool = False  # filtered as the tutor's own voice
    ordre: str = Field(default="", max_length=30)  # a direct order recognised by the browser
    annonce: str = Field(default="", max_length=1200)  # what the tutor said
    avant: Board | None = None
    apres: Board | None = None
    temps: dict[str, int] = Field(default_factory=dict, max_length=8)


def flat_words(text: str) -> list[str]:
    """Lower case, no accents nor punctuation: the words compared."""
    low = unicodedata.normalize("NFD", (text or "").lower().replace("œ", "oe"))
    low = "".join(c for c in low if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", low).split()


def word_error_rate(reference: str, heard: str) -> float:
    """Substitutions + insertions + deletions over the words of `reference` (0 when both are
    empty; 1 when only the reference is empty and something was heard)."""
    ref, hyp = flat_words(reference), flat_words(heard)
    if not ref:
        return 0.0 if not hyp else 1.0
    row = list(range(len(hyp) + 1))
    for i, r in enumerate(ref, 1):
        prev, row[0] = row[0], i
        for j, h in enumerate(hyp, 1):
            cur = min(row[j] + 1, row[j - 1] + 1, prev + (r != h))
            prev, row[j] = row[j], cur
    return row[len(hyp)] / len(ref)


def _overlap(a: str, b: str) -> float:
    x, y = set(flat_words(a)), set(flat_words(b))
    return len(x & y) / max(1, len(x | y))


def path_of(found: Any) -> str:
    """The path of a decision: asked again (refused once), a mini-step written by the scenario
    model (« tableau », « autrement »), or the exchange model alone."""
    if getattr(found, "failed", None) is not None:
        return "redemandee"
    if getattr(found, "forme", "") in ("tableau", "autrement"):
        return "sonnet"
    return "haiku"


def decision_of(found: Any) -> dict[str, Any]:
    """The decision as the trace keeps it (what the code will carry out)."""
    out = dict(found.public()) if found.ok else {}
    out |= {
        "ok": bool(found.ok),
        "forme": found.forme,
        "actes": [dict(a) for a in found.acts] if found.ok else [],
        "effacer": list(found.erase) if found.ok else [],
        "revenir": found.back_to if found.ok else 0,
        "avancer": found.forward if found.ok else 0,
        "effacer_tout": bool(found.ok and found.wipe),
        "remettre": bool(found.ok and found.restore),
        "sauter": bool(found.ok and found.skip),
        "impossible": bool(found.ok and found.impossible),
    }
    return out


def checks_of(found: Any) -> list[str]:
    """The checks that refused the decision (the causes of the code, never the student's
    words), and a refusal of the content."""
    out: list[str] = []
    first = getattr(found, "failed", None)
    if first is not None and first.cause:
        out.append(first.cause[:200])
    if not found.ok and found.cause:
        out.append(found.cause[:200])
    if getattr(found, "refused", False):
        out.append(f"refus: {found.category or 'autre'}")
    if found.ok and found.impossible:
        out.append("impossible")
    return out


# R29 (banc réel R28): the control that refused a decision, named (the start of its cause)
CONTROLS = (
    ("taire pour une vraie phrase", "demandes.silence_error"),
    ("dit redit le mot mal reconnu", "judge.misheard"),
    ("question posée avec la reprise", "judge.contradiction (question posée)"),
    ("question de précision sans ses 2", "demandes.quick_ask_error"),
    ("question de précision avec", "judge.contradiction (précision)"),
    ("exemple demandé", "demandes.example_form_error"),
    ("« … » est sa réponse", "judge.contradiction (je sais pas)"),
    ("réponse à côté", "coherence.beside"),
    ("redit une réponse", "coherence.repeated"),
    ("réponse juste dite", "coherence.verdict_words"),
    ("réponse fausse dite", "coherence.verdict_words"),
    ("verdict", "judge.contradiction (verdict)"),
    ("format", "format"),
    ("erreur", "erreur"),
)


def control_of(cause: str) -> str:
    """R29: the control behind a cause (« contrat: taire pour… » → `demandes.silence_error`);
    a cause not listed: its first words, quotes taken out."""
    text = redacted(cause or "").removeprefix("contrat: ").strip()
    for start, name in CONTROLS:
        if text.startswith(start):
            return name
    return text.split(" : ")[0][:80] or "inconnu"


def retry_of(found: Any) -> dict[str, str] | None:
    """R29: why a decision was asked again (`/cout` → `interventions[].redemande`, the
    bench): the control and its cause (never the student's words); None if not asked again."""
    first = getattr(found, "failed", None)
    if first is None:
        return None
    return {"controle": control_of(first.cause), "cause": redacted(first.cause)[:200]}


def retries(interventions: list[dict]) -> dict[str, int]:
    """R29: the decisions asked again, counted by control (`/cout` → `redemandes`)."""
    out: dict[str, int] = {}
    for e in interventions:
        name = (e.get("redemande") or {}).get("controle")
        if name:
            out[name] = out.get(name, 0) + 1
    return out


# R28 (essai du 12/12: `trace.ms` empty for the 7 interventions): the times of one oral
# intervention, in ms after the end of the speech, in the order they come
MS_KEYS = (
    ("texte_final", "texte_final"),
    ("decision", "decision"),
    ("premier_mot", "premiere_phrase"),
)


def ms_of(entry: dict) -> dict[str, Any]:
    """The times of an intervention (`/cout` → `interventions[].ms`): fin de parole (0) →
    texte final → décision → premier mot, from the browser (`temps`), with the API's own part
    (`api_decision_ms`: the decision call, `api_premier_mot_ms`: its first sentence streamed)
    and `manque`, the browser's times not received (a turn never traced, a typed one)."""
    times = entry.get("temps") or {}
    out: dict[str, Any] = {"fin_parole": 0} if times else {}
    for name, key in MS_KEYS:
        if isinstance(times.get(key), int | float):
            out[name] = int(times[key])
    if isinstance(times.get("accuse"), int | float):
        out["accuse"] = int(times["accuse"])
    if times.get("fin_texte"):
        out["fin_texte"] = times["fin_texte"]  # STT2: definitif, anticipe, remplace
    if entry.get("latency_s"):
        out["api_decision_ms"] = int(round(float(entry["latency_s"]) * 1000))
    if entry.get("debut_s"):
        out["api_premier_mot_ms"] = int(round(float(entry["debut_s"]) * 1000))
    missing = [name for name, _ in MS_KEYS if name not in out]
    if missing:
        out["manque"] = missing
    return out


FINAL_TEXT_TARGET_MS = 800  # STT2: p50 of « fin de parole → texte final »


def final_text(interventions: list[dict]) -> dict[str, Any]:
    """STT2: `/cout` → `texte_final`: fin de parole → texte final of the oral interventions
    (p50, p95, target 0.8 s) and how the text was decided (`fin_texte` of the browser)."""
    values = sorted(
        int(t["texte_final"])
        for e in interventions
        if isinstance(t := e.get("temps") or {}, dict)
        and isinstance(t.get("texte_final"), int | float)
        and not isinstance(t.get("texte_final"), bool)
    )
    hows: dict[str, int] = {}
    for e in interventions:
        how = (e.get("temps") or {}).get("fin_texte")
        if how:
            hows[how] = hows.get(how, 0) + 1
    p50 = round(statistics.median(values)) if values else None
    return {
        "n": len(values),
        "p50_ms": p50,
        "p95_ms": values[min(len(values) - 1, int(0.95 * len(values)))] if values else None,
        "cible_p50_ms": FINAL_TEXT_TARGET_MS,
        "tenu": None if p50 is None else p50 < FINAL_TEXT_TARGET_MS,
        "fin_texte": hows,
    }


def unjoined(interventions: list[dict], tour: int | None) -> dict | None:
    """R28: the intervention a trace belongs to: the one of its turn; without a turn that
    matches (the browser's turn counted apart), the last one that has no times yet. No turn
    at all: an answer to the step's question, not an intervention (None)."""
    if tour is None:
        return None
    found = next((e for e in reversed(interventions) if e.get("tour") == tour), None)
    if found is not None:
        return found
    last = interventions[-1] if interventions else None
    return last if last is not None and not last.get("temps") else None


def build(body: TraceBody, joined: dict | None, *, received_ms: int, plan: list[str]) -> dict:
    """The whole trace: the browser's part and what the API knows of the same turn (`joined`,
    an intervention or a direct order); `plan`, the ids of the plan (« revenir » N → its id)."""
    trace: dict[str, Any] = body.model_dump()
    trace["ms"] = ms_of({"temps": body.temps}) if body.temps else {}  # R28
    trace["recu"] = received_ms
    trace["moment"] = body.debut or received_ms
    if joined is not None and "ordre" in joined:  # a direct order
        trace["chemin"] = "direct"
        trace["ordre"] = joined["ordre"]
        trace["decision"] = {
            k: joined[k] for k in ("ordre", "revenir", "impossible") if k in joined
        }
        trace["controles"] = ["impossible"] if joined.get("impossible") else []
    elif joined is not None:
        trace["chemin"] = joined.get("chemin", "haiku")
        trace["decision"] = dict(joined.get("decision") or {})
        trace["controles"] = list(joined.get("controles") or [])
    else:
        trace["chemin"] = "direct" if body.ordre else ""
        trace["decision"] = {"ordre": body.ordre} if body.ordre else {}
        trace["controles"] = []
    back = trace["decision"].get("revenir")
    if isinstance(back, int) and 0 < back <= len(plan):
        trace["decision"]["revenir_id"] = plan[back - 1]
    return trace


def mismatch(trace: dict) -> str:
    """« exécuter »: why the board after does not match the decision ("" when it does, or
    when it cannot be told: no board after, an action impossible)."""
    before, after = trace.get("avant"), trace.get("apres")
    d = trace.get("decision") or {}
    if not after or d.get("impossible"):
        return ""
    seen = set(after.get("ids") or [])
    had = set((before or {}).get("ids") or [])
    names = {a.get("nom") for a in d.get("actes") or []}
    wipe = d.get("effacer_tout") or "effacer_tout" in names or d.get("ordre") == "effacer_tableau"
    kept = sorted(i for i in had & seen if not i.startswith("g_prog"))  # the programme stays
    if wipe and kept:
        return f"effacer tout : {len(kept)} élément(s) encore visible(s) ({kept[0]})"
    erased = list(d.get("effacer") or []) + [
        a.get("cible", "") for a in d.get("actes") or [] if a.get("nom") == "effacer"
    ]
    if left := [i for i in erased if i and i in seen]:
        return f"effacer {left[0]} : encore visible"
    if d.get("ordre") == "effacer_schema" and had and not (had - seen):
        return "effacer le schéma : rien n'a disparu"
    step = d.get("revenir_id") or (d.get("revenir") if isinstance(d.get("revenir"), str) else "")
    if step and after.get("etape") and after["etape"] != step:
        return f"retour à {step} : la leçon est à {after['etape']}"
    return ""


def _acted(trace: dict) -> bool:
    d = trace.get("decision") or {}
    if trace.get("chemin") == "direct":
        return bool(d.get("ordre")) and d.get("ordre") not in _UNDO_ORDERS
    names = {a.get("nom") for a in d.get("actes") or []}
    return bool(
        names & _ACTIONS
        or d.get("effacer")
        or d.get("effacer_tout")
        or d.get("revenir")
        or d.get("avancer")
        or d.get("sauter")
    )


def _undoes(trace: dict) -> bool:
    d = trace.get("decision") or {}
    names = {a.get("nom") for a in d.get("actes") or []}
    return d.get("ordre") in _UNDO_ORDERS or "annuler" in names or bool(d.get("remettre"))


def classify(traces: list[dict]) -> list[dict]:
    """Each trace with its stages (`categories`, with the reason of each) and the beta's
    signals (`signaux`): a copy, the traces in the order they were said."""
    out: list[dict] = []
    for i, t in enumerate(traces):
        why: dict[str, str] = {}
        if t.get("echo"):
            why["entendre"] = "écho filtré (la voix du tuteur prise pour l'élève)"
        elif t.get("provisoire") and t.get("transcription"):
            wer = word_error_rate(t["provisoire"], t["transcription"])
            if wer > HEARD_APART:
                why["entendre"] = f"transcription définitive loin de la provisoire ({wer:.0%})"
        if t.get("chemin") == "redemandee":
            why["comprendre"] = "décision redemandée (refusée une fois)"
        later = [n for n in traces[i + 1 :] if n["moment"] - t["moment"] <= UNDO_WINDOW_MS]
        if _acted(t) and any(_undoes(n) for n in later):
            why["comprendre"] = "« remets » dans les 10 s après l'action"
        if wrong := mismatch(t):
            why["executer"] = wrong
        announce = [c for c in t.get("controles") or [] if any(k in c for k in _ANNOUNCE)]
        if announce:
            why["annoncer"] = announce[0]
        signals: list[str] = []
        earlier = [p for p in traces[:i] if t["moment"] - p["moment"] <= REPEAT_WINDOW_MS]
        said = t.get("nettoye") or t.get("transcription") or ""
        if said and any(
            _overlap(said, p.get("nettoye") or p.get("transcription") or "") >= SAME_SENTENCE
            for p in earlier
        ):
            signals.append("phrase répétée en moins de 10 s")
        if earlier and _acted(earlier[-1]):
            if _undoes(t):
                signals.append("« remets » juste après une action")
            elif _NO.match(" ".join(flat_words(said))):
                signals.append("« non » juste après une action")
        out.append(t | {"categories": why, "signaux": signals})
    return out


def journal_line(trace: dict, stages: dict[str, str]) -> str:
    """The journal's line of a trace: never the student's words nor the tutor's sentence."""
    times = trace.get("temps") or {}
    shown = ", ".join(f"{k} {v / 1000:.2f} s" for k, v in times.items())
    before = trace.get("avant") or {}
    after = trace.get("apres") or {}
    return (
        f"chemin {trace.get('chemin') or '-'}, ordre {trace.get('ordre') or '-'}, "
        f"écho {'oui' if trace.get('echo') else 'non'}, "
        f"mots {len(flat_words(trace.get('transcription', '')))}, "
        f"contrôles {len(trace.get('controles') or [])}, "
        f"tableau {len(before.get('ids') or [])}→{len(after.get('ids') or [])} "
        f"({before.get('etape') or '-'}→{after.get('etape') or '-'}), "
        f"raté {'/'.join(stages) or 'aucun'}, temps {shown or '-'}"
    )


def summary(traces: list[dict]) -> dict[str, Any]:
    """The count of misses by stage and of the beta's signals (`/cout`, `/dev/traces`)."""
    done = classify(traces)
    by = {s: sum(1 for t in done if s in t["categories"]) for s in STAGES}
    signals: dict[str, int] = {}
    for t in done:
        for s in t["signaux"]:
            signals[s] = signals.get(s, 0) + 1
    return {"nombre": len(done), "rates": by, "signaux": signals}


_QUOTED = _rx(r"«[^»]*»")


def redacted(text: str) -> str:
    """A cause of the code for the journals: what it quotes (« … », the student's words in
    « réponse à côté ») taken out."""
    return _QUOTED.sub("« … »", text or "")
