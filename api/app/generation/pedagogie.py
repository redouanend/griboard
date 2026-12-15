"""Q7 (DECISIONS 13/12 19 h 15, trial of 19 h, points 2, 3, 8, 10): notions understood,
transitions, the board as the skeleton of the speech.

- **Bases first** (`roles`, `role_note`): the plan of a notion is read by position, never by
  its titles: step 1 the prerequisites in plain words (`bases`), step 2 the schema of how it
  works, built step by step (`schema`), step 3 a concrete example followed from end to end on
  that schema (`exemple`); a plan shorter than `BASES_MIN` merges schema and example in step 2.
  The role is told to the model with the step (`adapt_note`), the schema is the running image
  of the lesson (`structure.objets`: declared new at step 2, taken up after), and the first
  question comes at the end of the schema (step 2, Q12), the example explains
  (`questions.example_index`).
- **One schema per explanation step of a notion** (`schema_error`): refused once (the first
  answer of a step), then signalled; never on step 1 (the start is never delayed, F2), on
  « À retenir » nor on a mini-step.
- **The board is the skeleton of the speech** (`skeleton_beats`): a beat that writes a text
  sharing no word with its sentence is signalled; two such beats in one step: refused once
  (the faulty beats asked again), then signalled.
- **Transitions** (`announces`): the last sentence of a step announces the next one (asked by
  the prompt, signalled by the content bench when no word of the next title is said).
Raw JSON only, no call, patterns only (never Python's evaluation).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.scenario.report import Problem

BASES_MIN = 6  # main steps from which the plan has bases, schema and example apart
SCHEMA_ID = "schema"  # the schema of how it works, when the plan declares no running image
ROLES = ("bases", "schema", "exemple")
SKELETON_REFUSED = 2  # beats written off the speech in one step: refused (once)
WORDS_MIN = 2  # meaningful words a text must have to be compared
# the elements that draw a schema (engines live in a figure; a table may stand alone)
SCHEMA_TYPES = frozenset({"figure", "table", "flow", "timeline", "tree", "crowd", "icon_array"})
GESTURES = ("circle", "underline", "mark", "box", "highlight", "pulse")
_rx = re.compile  # patterns only
_MATH = _rx(r"\$[^$]*\$|\{\{[^}]*\}\}")  # a formula, a live value
_WORD = _rx(r"[a-z]+")  # numbers aside (« 20 » written, « vingt » said)
_STOP = frozenset(
    """le la les l un une des de du d a au aux en et ou sur sous pour par avec sans dans ce cet
    cette ces ca cela ici on il elle ils elles nous vous tu te t je j me m se s y est sont etre
    a ai as avons ont qui que qu quoi dont ou plus moins tres bien tout toute tous toutes pas ne
    n ni si mais donc car puis alors comme aussi meme fait faire peut voir voici voila chaque
    entre vers chez leur leurs son sa ses mon ma mes ton ta tes notre votre lui eux the of and to
    is are in on for with it this that be an or as by at from""".split()
)


def _dump(step: Any) -> dict:
    if isinstance(step, dict):
        return step
    return step.model_dump(mode="json", by_alias=True, exclude_none=True)


def _mini(step_id: str) -> bool:
    return re.fullmatch(r"q\d+t?", str(step_id)) is not None


def _retenir(title: str) -> bool:
    return "retenir" in title.casefold()


# --- the words of a text ----------------------------------------------------------------------


def _plain(text: str) -> str:
    t = unicodedata.normalize("NFD", str(text).casefold().replace("’", "'"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _stem(word: str) -> str:
    """A rough stem: the first 5 letters (« récupère », « récupération » → « recup »)."""
    return word[:5] if len(word) > 5 and not word.isdigit() else word


def words(text: str) -> set[str]:
    """The meaningful words of a text (accents, `**` and `$…$` formulas left out), stemmed."""
    plain = _plain(_MATH.sub(" ", str(text).replace("**", " ")))
    return {_stem(w) for w in _WORD.findall(plain) if w not in _STOP and len(w) > 2}


# --- 1. bases first: the roles of a notion's plan ----------------------------------------------


def roles(plan: list[Any]) -> dict[str, str]:
    """Step id → its role in a notion's plan (`bases`, `schema`, `exemple`), by position: the
    steps of the plan, mini-steps and « À retenir » aside."""
    mains = [p for p in plan if not _mini(p.id)]
    if len(mains) < 3:
        return {}
    out = {mains[0].id: "bases"}
    if len(mains) >= BASES_MIN:
        out[mains[1].id] = "schema"
        if not _retenir(mains[2].title):
            out[mains[2].id] = "exemple"
    elif not _retenir(mains[1].title):
        out[mains[1].id] = "exemple"  # short plan: the schema and the example together
    return out


ROLE_NOTES = {
    "bases": (
        "Rôle de cette étape (notion, « les bases d'abord ») : **les prérequis en mots "
        "simples**, ce qu'il faut savoir avant (chaque mot technique dit simplement, une image "
        "par idée), sans encore le fonctionnement."
    ),
    "schema": (
        "Rôle de cette étape : **le schéma du fonctionnement** (pipeline, architecture, flux de "
        "données, acteurs ; en maths l'image centrale), construit **pas à pas** pendant la voix "
        "(`parts` puis `reveal`, une boîte ou une flèche par temps) ; il revient dans les "
        "étapes suivantes."
    ),
    "exemple": (
        "Rôle de cette étape : **un exemple concret suivi de bout en bout** sur le schéma déjà "
        "au tableau (une vraie question qui le traverse, un vrai jeu de données, de vrais "
        "nombres), chaque temps sur la boîte où en est l'exemple."
    ),
    "exemple_court": (
        "Rôle de cette étape : **le schéma du fonctionnement construit pas à pas, puis un "
        "exemple concret suivi de bout en bout dessus** (une vraie question, de vraies données)."
    ),
}


def role_note(plan: list[Any], step_id: str) -> str:
    """What the role of the step written next asks (one line), '' if none."""
    role = roles(plan).get(step_id)
    if role is None:
        return ""
    mains = [p for p in plan if not _mini(p.id)]
    if role == "exemple" and len(mains) < BASES_MIN:
        role = "exemple_court"
    return ROLE_NOTES[role]


def schema_step(plan: list[Any]) -> Any | None:
    """The plan item where the schema of how it works is drawn first (step 2), or None."""
    mains = [p for p in plan if not _mini(p.id)]
    return mains[1] if len(mains) >= 3 and not _retenir(mains[1].title) else None


# --- 2. one schema per explanation step of a notion ---------------------------------------------


def _beats(raw: dict) -> list[dict]:
    beats = [b for b in raw.get("beats") or [] if isinstance(b, dict)]
    q = raw.get("question")
    if isinstance(q, dict):
        beats += [b for b in q.get("solution") or [] if isinstance(b, dict)]
    return beats


def _has_type(el: Any) -> bool:
    if not isinstance(el, dict):
        return False
    if el.get("type") in SCHEMA_TYPES:
        return True
    return any(_has_type(child) for child in el.get("items") or [])


def draws_schema(step: Any) -> bool:
    """The step draws a schema: a figure or an engine, a drawing added into one already on the
    board (`in`), parts of one revealed (`reveal`) or pointed at (`eff.r1c1`: the explanation
    goes on over the schema)."""
    for beat in _beats(_dump(step)):
        for act in beat.get("do") or []:
            if not isinstance(act, dict):
                continue
            if act.get("do") == "reveal":
                return True
            if act.get("do") in GESTURES and "." in str(act.get("id") or ""):
                return True
            el = act.get("el") if act.get("do") == "draw" else None
            if isinstance(el, dict) and (_has_type(el) or isinstance(el.get("in"), str)):
                return True
    return False


def schema_needed(header: Any, step: Any) -> bool:
    """An explanation step of a notion (the plan's steps but the first, « À retenir », the « À
    toi » steps and the mini-steps; a notebook board)."""
    if getattr(header, "mode", "") != "notion" or getattr(header, "layout", "") != "cahier":
        return False
    sid = str(_dump(step).get("id"))
    mains = [p for p in header.plan if not _mini(p.id)]
    if _mini(sid) or not mains or sid == mains[0].id:
        return False
    item = next((p for p in mains if p.id == sid), None)
    if item is None or _retenir(item.title) or item is mains[-1]:
        return False
    # a « À toi » step (added by the code after the example, Q4) makes the student apply what
    # was explained: a question, not an explanation step
    return not _plain(item.title).startswith("a toi")


def schema_error(header: Any, step: Any) -> str:
    """The error of an explanation step of a notion that draws no schema, '' if none."""
    if not schema_needed(header, step) or draws_schema(step):
        return ""
    sid = _dump(step).get("id")
    return (
        f"schema_missing: step `{sid}` explains a notion: build one schema in it during the"
        " voice (a figure: boxes and arrows `flow`, a `timeline`, a comparison `table` grid, a"
        " cycle, a drawing), or add to the schema already on the board (a drawing with"
        ' `"in": "<figure>"`, or `reveal` of its next parts)'
    )


# --- 3. the board is the skeleton of the speech -------------------------------------------------


def _heading(el: dict) -> bool:
    """A section heading (bold, large, or all in `**…**`): it names, it does not say."""
    text = str(el.get("text") or "").strip()
    whole_bold = text.startswith("**") and text.endswith("**") and text.count("**") == 2
    return bool(el.get("bold")) or el.get("size") in ("l", "xl") or whole_bold


def _written(el: Any) -> list[str]:
    """The texts an element writes in the column (a text, a list, a note, the boxes and arrows
    of a flow); the labels of a figure (`in`, `at`) and the headings aside."""
    if not isinstance(el, dict) or isinstance(el.get("in"), str):
        return []
    if el.get("at") is not None or el.get("points_to"):  # a label placed near a drawing
        return []
    out: list[str] = []
    kind = el.get("type")
    if kind in ("text", "note"):
        if not _heading(el):
            out.append(str(el.get("text") or ""))
    elif kind == "list":
        out += [str(i.get("text", i) if isinstance(i, dict) else i) for i in el.get("items") or []]
    elif kind == "flow":
        out += [str(b.get("text") or "") for b in el.get("boxes") or [] if isinstance(b, dict)]
        out += [str(a.get("label") or "") for a in el.get("arrows") or [] if isinstance(a, dict)]
    elif kind == "figure":
        for child in el.get("items") or []:
            if isinstance(child, dict) and child.get("type") == "flow":
                out += _written(child)
    return out


def beat_off_speech(beat: dict) -> bool:
    """The beat writes a text (two meaningful words at least) sharing no word with its
    sentence: the board says something else than the voice."""
    said = words(beat.get("say") or "")
    texts = [
        t
        for act in beat.get("do") or []
        if isinstance(act, dict) and act.get("do") == "draw"
        for t in _written(act.get("el"))
    ]
    shown = set().union(*(words(t) for t in texts)) if texts else set()
    return len(shown) >= WORDS_MIN and not (shown & said)


def skeleton_beats(step: Any, played: int = 0) -> list[int]:
    """The beats (indexes of `beats`) written off the speech, the beats already played aside."""
    raw = _dump(step)
    beats = raw.get("beats") or []
    return [
        i for i, b in enumerate(beats) if i >= played and isinstance(b, dict) and beat_off_speech(b)
    ]


def skeleton_problems(step: Any, played: int = 0) -> list[Problem]:
    """The beats asked again when the step writes off the speech `SKELETON_REFUSED` times or
    more; [] otherwise (one beat: signalled only)."""
    found = skeleton_beats(step, played)
    if len(found) < SKELETON_REFUSED or _mini(str(_dump(step).get("id"))):
        return []
    sid = str(_dump(step).get("id"))
    return [
        Problem(
            "skeleton",
            sid,
            f"beats[{i}]",
            (),
            f"skeleton: beats[{i}] writes a text with no word of its sentence: the board shows"
            " the key word, the structure or the schema of what this beat says (not another"
            " content, not the whole sentence)",
        )
        for i in found
    ]


def skeleton_warning(step: Any, played: int = 0) -> str:
    found = skeleton_beats(step, played)
    if not found:
        return ""
    sid = _dump(step).get("id")
    return f"ecrit_oral: step `{sid}` writes off its speech in beat(s) {found}"


# --- 4. transitions -----------------------------------------------------------------------------


def last_said(step: Any) -> str:
    beats = _beats(_dump(step))
    return str(beats[-1].get("say") or "") if beats else ""


def announces(step: Any, next_title: str) -> bool:
    """The last sentence of a step names something of the next step's title (one word)."""
    title = re.sub(r"^\s*(?:\d+\s*[).]\s*|à toi\s*:\s*)", "", next_title, flags=re.I)
    return bool(words(title) & words(last_said(step)))


# --- 5. the plan of a notion by ROLE_PLAN_NOTION -----------------------------------------------


def merged_plan(header: Any, planned: Any) -> Any | None:
    """The start's header with the plan of `planned` from step 2 on (step 1, the bases, is the
    start's: it is being written; ids already taken renamed), its `length` when longer; None
    when the plan given is too short to use (fewer than 3 steps after the bases)."""
    first = next((p for p in header.plan if not _mini(p.id)), None)
    rest = [p for p in list(planned.plan)[1:] if not _mini(p.id)]
    if first is None or len(rest) < 3:
        return None
    taken = {first.id}
    numbers = [int(m.group(1)) for p in rest if (m := re.fullmatch(r"s(\d+)", p.id))]
    n = max([*numbers, 1])
    plan = [first]
    for p in rest:
        if p.id in taken:
            n += 1
            p = p.model_copy(update={"id": f"s{n}"})
        taken.add(p.id)
        plan.append(p)
    update: dict = {"plan": plan}
    lengths = ("court", "moyen", "long")
    mine, theirs = getattr(header, "length", None), getattr(planned, "length", None)
    if theirs in lengths and (mine not in lengths or lengths.index(theirs) > lengths.index(mine)):
        update["length"] = theirs
    return header.model_copy(update=update)
