"""Q4 (DECISIONS 12/12 22 h, bench Q3 of 12/12 21 h 46): what matters is imposed by the plan and
checked by the code, not only asked by the prompt (the rules written in the prompt were not
followed: no question of method, final results missing, the running image dropped).

The plan of the start, fitted by the code (never a call, never a refused plan):
- **exercise**: each numbered sub-question of the statement has its step (a missing one is
  added before « À retenir », titled from the statement); at least one question of method
  (`genre` `methode`: « À ton avis, on fait quoi ? ») declared in the plan, added before the
  first question step when the model declared none; a method step is followed by the step
  where the student computes (added when the next step is another sub-question);
- **notion**: at least 3 questions (4 in higher education: `prepa_bts_but`, `licence`,
  `master`), one of them right after the example: « À toi » steps added after the example.
The running image (`objets`): the figure declared `nouveau:<id>` at step 1 or 2 (else the first
figure drawn there) is taken up (`reprend:<id>`) by at least 2 later steps; the code completes
the plan's declarations, told to the model with the step (`objet_note`), signalled when the
step does not draw in it (`objet_warning`).
The final results (`final_steps`, `result_error`): the last step of each numbered sub-question
boxes its result (value and unit, expression, complete code with `return`).
Raw JSON or models only, patterns only, never Python's evaluation.
"""

from __future__ import annotations

import re
from typing import Any

from app.generation.plan_fit import plan_count
from app.generation.questions import example_index, exempt
from app.scenario.models import PlanItem

_rx = re.compile  # patterns only
SUP_LEVELS = ("prepa_bts_but", "licence", "master")
NOTION_QUESTIONS = 3  # questions of a notion at least (one after the example)
NOTION_QUESTIONS_SUP = 4  # in higher education
ADDED_DUR = 45.0  # seconds of a step added by the code
ADDED_MAX = 4  # steps the code adds at most (else the plan is kept as written, logged)
TITLE_MAX = 80
METHOD_TITLE = "À ton avis, on fait quoi ?"
COMPUTE_TITLE = "À toi le calcul"
YOUR_TURN = "À toi : "
_MINI = _rx(r"q\d+t?")
_SUB = _rx(r"(?:^|[\s;:.])(\d{1,2})\s*[)°]\s")
_TITLE_NUM = _rx(r"^\s*(?:question\s*)?(\d{1,2})\s*[).°]", re.I)
_CODE = _rx(r"(?i)\bpython\b|\bdef\s+\w+\(|\bfonction\s+\w+\s*\(")


def _mini(step_id: str) -> bool:
    return _MINI.fullmatch(step_id) is not None


def _short(text: str, n: int = TITLE_MAX) -> str:
    text = " ".join(text.split())
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def subquestion_texts(statement: str) -> list[tuple[str, str]]:
    """The numbered sub-questions of a statement (« 1) Calculer… 2) … »), their number and
    text; [] when fewer than 2."""
    marks = list(_SUB.finditer(statement or ""))
    out: list[tuple[str, str]] = []
    for k, m in enumerate(marks):
        if any(n == m.group(1) for n, _ in out):
            continue
        end = marks[k + 1].start() if k + 1 < len(marks) else len(statement)
        out.append((m.group(1), statement[m.end() : end].strip(" .;")))
    return out if len(out) >= 2 else []


def title_number(title: str) -> str | None:
    """The sub-question a plan title names (« 2) Montrer que… », « Question 2 : … »)."""
    m = _TITLE_NUM.match(title or "")
    return m.group(1) if m else None


def is_retenir(item: PlanItem) -> bool:
    return "retenir" in item.title.casefold()


def higher(header: Any) -> bool:
    return getattr(header, "niveau", None) in SUP_LEVELS


def _new_id(base: str, tag: str, taken: set[str]) -> str:
    stem = re.sub(r"[^a-z0-9_]", "", base.lower())[:24] or "s"
    if not stem[0].isalpha():
        stem = "s" + stem
    k = 1
    while True:
        cand = f"{stem}_{tag}" if k == 1 else f"{stem}_{tag}{k}"
        if cand not in taken and not _mini(cand):
            taken.add(cand)
            return cand
        k += 1


def _item(pid: str, title: str, genre: str | None = None) -> PlanItem:
    data: dict = {"id": pid, "title": _short(title), "kind": "question", "dur": ADDED_DUR}
    if genre:
        data["genre"] = genre
    return PlanItem.model_validate(data)


def _askable(plan: list[PlanItem], example_first: bool) -> list[str]:
    """The ids of the plan that get a question in the « Je participe » mode."""
    return [p.id for p in plan if not _mini(p.id) and not exempt(plan, p.id, False, example_first)]


def _exercise(plan: list[PlanItem], statement: str, notes: list[str]) -> list[PlanItem]:
    taken = {p.id for p in plan}
    out = list(plan)
    # Q6 (point 2): a step titled with a sub-question the statement does not have goes
    numbers = {n for n, _ in subquestion_texts(statement)}
    if numbers:
        invented = [
            p
            for k, p in enumerate(out)
            if k > 0
            and not _mini(p.id)
            and not is_retenir(p)
            and title_number(p.title) not in (None, *numbers)
        ]
        if invented and len(out) - len(invented) >= 3:
            out = [p for p in out if p not in invented]
            notes.append(
                "sous-question(s) absente(s) de l'énoncé retirée(s) du plan : "
                + ", ".join(f"`{p.id}`" for p in invented)
            )
    # 1. each numbered sub-question has its step (added before « À retenir »)
    named = {title_number(p.title) for p in out}
    end = len(out) - 1 if len(out) > 1 and (is_retenir(out[-1]) or len(out) > 2) else len(out)
    added = []
    for n, text in subquestion_texts(statement):
        if n not in named and len(out) > 1:
            prev = out[end - 1] if end > 0 else out[0]
            item = _item(_new_id(prev.id, f"q{n}", taken), f"{n}) {text}")
            out.insert(end, item)
            end += 1
            added.append(n)
    if added:
        notes.append("sous-question(s) ajoutée(s) au plan : " + ", ".join(added))
    # 2. a question of method declared, else added before the first question step
    askable = _askable(out, False)
    if askable and not any(p.genre == "methode" for p in out if p.id in askable):
        first = next(i for i, p in enumerate(out) if p.id == askable[0])
        n = title_number(out[first].title)
        title = f"{n}) {METHOD_TITLE}" if n else METHOD_TITLE
        out.insert(first, _item(_new_id(out[first].id, "m", taken), title, "methode"))
        notes.append(f"question de méthode ajoutée avant `{out[first + 1].id}`")
    # 3. after a method step, the student computes (a step of the same sub-question)
    k = 0
    while k < len(out):
        item = out[k]
        if item.genre == "methode" and item.id in _askable(out, False):
            nxt = out[k + 1] if k + 1 < len(out) else None
            n = title_number(item.title)
            same = (
                nxt is not None
                and nxt.id in _askable(out, False)
                and nxt.genre != "methode"
                and (n is None or title_number(nxt.title) in (n, None))
            )
            if not same:
                title = f"{n}) {COMPUTE_TITLE}" if n else COMPUTE_TITLE
                out.insert(k + 1, _item(_new_id(item.id, "c", taken), title, "calcul"))
                notes.append(f"étape de calcul ajoutée après la méthode `{item.id}`")
        k += 1
    return out


def _notion(plan: list[PlanItem], need: int, notes: list[str]) -> list[PlanItem]:
    out = list(plan)
    taken = {p.id for p in out}
    mains = [p for p in out if not _mini(p.id)]
    if len(mains) < 3:
        return out
    have = len(_askable(out, True))
    if have >= need:
        return out
    # « À toi » steps: the first right after the example (step 2; Q7: step 3 after the bases
    # and the schema), the next before « À retenir »
    example = mains[example_index(len(mains))]
    at = out.index(example) + 1
    added = []
    while len(_askable(out, True)) < need:
        prev = out[at - 1]
        title = YOUR_TURN + (example.title if prev.id == example.id else prev.title)
        item = _item(_new_id(prev.id, "a", taken), title)
        out.insert(at, item)
        added.append(item.id)
        last = out[-1]
        at = len(out) - 1 if (is_retenir(last) or at >= len(out) - 1) else at + 1
        if len(added) > need:  # never more than asked (a plan that cannot ask: stop)
            break
    notes.append(
        f"notion : {have} question(s) au plan, {len(added)} étape(s) « À toi » ajoutée(s)"
        f" ({need} au moins)"
    )
    return out


def notion_schema(header: Any, mock: bool = False) -> tuple[Any, list[str]]:
    """Q7 (« les bases d'abord »): the schema of how a notion works is its running image, drawn
    new at step 2 (`nouveau:schema` when the plan declares none there; a figure declared new at
    step 1 is then only the image of the bases), taken up later (`objets`). Any mode."""
    from app.generation.pedagogie import SCHEMA_ID, schema_step

    if mock or getattr(header, "mode", "") != "notion":
        return header, []
    second = schema_step(list(header.plan))
    if second is None or (second.objet or "").startswith("nouveau:"):
        return header, []
    first = next(p for p in header.plan if not _mini(p.id))
    plan = []
    for p in header.plan:
        if p.id == second.id:
            p = p.model_copy(update={"objet": f"nouveau:{SCHEMA_ID}"})
        elif p.id == first.id and (p.objet or "").startswith("nouveau:"):
            p = p.model_copy(update={"objet": None})
        plan.append(p)
    note = f"notion : schéma du fonctionnement déclaré à `{second.id}` (`nouveau:{SCHEMA_ID}`)"
    return header.model_copy(update={"plan": plan}), [note]


def structured(header: Any, statement: str, *, mode: str, mock: bool) -> tuple[Any, list[str]]:
    """The header whose plan has the structure of Q4 (see the module), and what the code did
    (one line each). Unchanged in the « J'écoute » mode, the mock exam and an exam board."""
    if mock or mode != "interactif" or header.mode not in ("exercise", "notion"):
        return header, []
    notes: list[str] = []
    if header.mode == "exercise":
        plan = _exercise(list(header.plan), statement, notes)
    else:
        need = NOTION_QUESTIONS_SUP if higher(header) else NOTION_QUESTIONS
        plan = _notion(list(header.plan), need, notes)
    if not notes:
        return header, []
    if plan_count(plan) - plan_count(header.plan) > ADDED_MAX:  # never a plan blown up
        return header, [f"structure non appliquée : plus de {ADDED_MAX} étapes à ajouter"]
    return header.model_copy(update={"plan": plan}), notes


# --- the method question, declared in the plan ---------------------------------------------


def declared_genre(plan: list[PlanItem], step_id: str) -> str | None:
    item = next((p for p in plan if p.id == step_id), None)
    return item.genre if item is not None and item.kind == "question" else None


# --- the final result of each sub-question -------------------------------------------------


def final_steps(plan: list[PlanItem], statement: str) -> dict[str, str]:
    """Step id → the sub-question it ends (the last step of the plan naming it)."""
    numbers = {n for n, _ in subquestion_texts(statement)}
    last: dict[str, str] = {}
    for p in plan:
        n = title_number(p.title)
        if n in numbers and not _mini(p.id):
            last[n] = p.id
    return {sid: n for n, sid in last.items()}


def _dump(step: Any) -> dict:
    if isinstance(step, dict):
        return step
    return step.model_dump(mode="json", by_alias=True, exclude_none=True)


def _boxes(beats: list) -> list[str]:
    return [
        str(a.get("id") or "")
        for b in beats
        if isinstance(b, dict)
        for a in b.get("do") or []
        if isinstance(a, dict) and a.get("do") == "box"
    ]


def result_error(plan: list[PlanItem], statement: str, step: Any) -> str:
    """The error of the last step of a numbered sub-question whose result is not boxed (in
    its beats, or in the solution of its question), '' if none; with code asked (Python, a
    function), the code written in full with its `return`."""
    raw = _dump(step)
    n = final_steps(plan, statement).get(str(raw.get("id")))
    if n is None:
        return ""
    q = raw.get("question") if isinstance(raw.get("question"), dict) else {}
    boxed = _boxes(raw.get("beats") or []) + _boxes(q.get("solution") or [])
    if not boxed:
        return (
            f"final_result: step `{raw.get('id')}` ends the sub-question {n}) of the statement:"
            " its result is written then boxed (`box`) before « À retenir », in the beats (or"
            " in the solution of its question): the value with its unit, the expression, or"
            " the complete code with its `return`"
        )
    if _CODE.search(statement or "") and "return" not in str(raw):
        return (
            f"final_result: step `{raw.get('id')}` ends the sub-question {n}): the code is"
            " written in full (with `def` and its `return`) and boxed"
        )
    return ""


def boxed_result(step: dict) -> dict | None:
    """The last resort (the code, no call): the last formula or text written by the solution
    (else by the beats) boxed in the same beat; None when nothing can be boxed."""
    import copy

    out = copy.deepcopy(step)
    q = out.get("question") if isinstance(out.get("question"), dict) else None
    for beats in ([q.get("solution") or []] if q else []) + [out.get("beats") or []]:
        for beat in reversed(beats):
            if not isinstance(beat, dict):
                continue
            for act in reversed(beat.get("do") or []):
                el = act.get("el") if isinstance(act, dict) and act.get("do") == "draw" else None
                if isinstance(el, dict) and el.get("type") in ("math", "text") and el.get("id"):
                    beat["do"] = [*beat.get("do", []), {"do": "box", "id": el["id"]}]
                    return out
    return None


# --- the running image (objects declared in the plan) --------------------------------------


def _figures(raw: dict) -> list[str]:
    out = []
    beats = list(raw.get("beats") or [])
    q = raw.get("question")
    if isinstance(q, dict):
        beats += q.get("solution") or []
    for b in beats:
        for a in (b.get("do") or []) if isinstance(b, dict) else []:
            el = a.get("el") if isinstance(a, dict) and a.get("do") == "draw" else None
            if isinstance(el, dict) and el.get("type") == "figure" and el.get("id"):
                out.append(str(el["id"]))
    return out


def objets(plan: list[PlanItem], steps: list[Any]) -> dict[str, str]:
    """Step id → its object (`nouveau:<id>` / `reprend:<id>`): the plan's declarations, and the
    running image (declared new at step 1 or 2, else the first figure drawn there) taken up by
    at least 2 later steps (the steps without an object first, « À retenir » never)."""
    mains = [p for p in plan if not _mini(p.id)]
    out = {p.id: p.objet for p in mains if getattr(p, "objet", None)}
    running, start = None, 0
    for k, p in enumerate(mains[:2]):
        if (getattr(p, "objet", None) or "").startswith("nouveau:"):
            running, start = p.objet.split(":", 1)[1], k
            break
    if running is None:
        written = {(_dump(s).get("id")): _dump(s) for s in steps}
        for k, p in enumerate(mains[:2]):
            figs = _figures(written[p.id]) if p.id in written else []
            if figs:
                running, start = figs[0], k
                break
    if running is None:
        return out
    later = [p for p in mains[start + 1 :] if not is_retenir(p) and p is not mains[-1]]
    taken = sum(1 for p in later if out.get(p.id) == f"reprend:{running}")
    for p in later:
        if taken >= 2:
            break
        if p.id not in out:
            out[p.id] = f"reprend:{running}"
            taken += 1
    return out


def objet_note(objet: str | None) -> str:
    """The object of the step written next, told to the model (one line)."""
    if not objet:
        return ""
    kind, fig = objet.split(":", 1)
    if kind == "nouveau":
        return (
            f"Objet de cette étape : dessine la figure `{fig}`, construite pendant la voix ; elle"
            " reviendra dans les étapes suivantes."
        )
    return (
        f"Objet de cette étape : reprends la figure `{fig}` (déjà au tableau) par un **nouveau"
        f' dessin** dedans (`"in": "{fig}"` : une donnée placée, une flèche, un état qui'
        " change), pas seulement un geste."
    )


def objet_warning(objet: str | None, step: Any) -> str:
    """Signalled (never refused): the step does not do what its object says."""
    if not objet:
        return ""
    raw = _dump(step)
    kind, fig = objet.split(":", 1)
    if kind == "nouveau":
        return "" if fig in _figures(raw) else f"objet: step `{raw.get('id')}` never draws `{fig}`"
    text = str(raw)
    if f"'in': '{fig}'" in text or fig in _figures(raw):
        return ""
    return f"objet: step `{raw.get('id')}` takes `{fig}` up by no new drawing (`in`)"


# --- Q6 (point 2): the quantities the statement asks for, boxed before « À retenir » --------

# a clause that asks for something (« Calculer V(X) », « en déduire Aⁿ », « Quel est le pH »)
_ASK = _rx(
    r"(?i)\b(?:calcule[rz]?|d[ée]termine[rz]?|donne[rz]?|exprime[rz]?|en\s+d[ée]dui(?:re|s|sez)"
    r"|trouve[rz]?|quel(?:le)?s?\s+(?:est|sont|vaut)|que\s+vaut|r[ée]soudre|r[ée]sous|r[ée]solvez"
    r"|estime[rz]?)\b"
)
_ASK_END = _rx(
    r"(?<=[.!?;])\s|(?<![−\-+*/=(×])\s(?=\d{1,2}\s*[)°]\s)"
    r"|\bpuis\b|\bsachant\b|\bavec\b|\bsi\b"
)
_SYMBOLS = [
    _rx(r"\b[A-Z]\s*\(\s*[A-Za-z](?:\s*[=<>≤≥]\s*\d+)?\s*\)"),  # E(X), V(X), P(X = 2)
    _rx(r"\b[A-Za-z](?:\s*\^\s*\{?\s*[a-z0-9]+\s*\}?|[ⁿ²³])"),  # Aⁿ, A^n
    _rx(r"\b[A-Za-z]{1,2}_\{?[A-Za-z0-9]{1,4}\}?"),  # u_n, U_R, R_eq
    _rx(r"\bpH\b"),
]
# the physical quantities asked by their name, with their usual symbol
_NAMED = {
    "poids": "P",
    "masse": "m",
    "résistance": "R",
    "intensité": "I",
    "tension": "U",
    "concentration": "C",
    "vitesse": "v",
    "énergie": "E",
    "puissance": "P",
    "accélération": "a",
    "durée": "t",
    "période": "T",
    "fréquence": "f",
}
_EQUATION_LETTER = _rx(r"(?<![A-Za-z])([a-z])(?![A-Za-z(])")


def _norm_symbol(text: str) -> str:
    text = text.replace("ⁿ", "^n").replace("²", "^2").replace("³", "^3")
    return re.sub(r"[\s${}\\]", "", text).replace("^", "").replace("_", "")


def asked_quantities(statement: str) -> list[str]:
    """The quantities a statement asks for (« Donner E(X) et V(X) » → E(X), V(X) ; « Résoudre
    3(x − 2) = 5x + 4 » → x ; « Calculer le poids sur la Lune » → poids), in order, 8 at most.
    Patterns only: a quantity asked in other words is not found (never refused for it)."""
    text = statement or ""
    out: list[str] = []
    for m in _ASK.finditer(text):
        rest = text[m.end() : m.end() + 160]
        stop = _ASK_END.search(rest)
        clause = rest[: stop.start()] if stop else rest
        found: list[str] = []
        if m.group(0).casefold().startswith(("résou", "resou", "résol", "resol")):
            if "=" in clause:  # the unknown of the equation (one letter)
                letters = {x for x in _EQUATION_LETTER.findall(clause.split("$")[0] + clause)}
                letters -= {"e"}  # e: a constant or a word
                if len(letters) == 1:
                    found.append(letters.pop())
        else:
            for pat in _SYMBOLS:
                found += [s.group(0) for s in pat.finditer(clause)]
            low = clause.casefold()
            for name in [] if found else _NAMED:  # a symbol named: its name is not counted
                if re.search(rf"\b{name}\b", low):
                    found.append(name)
        for q in found:
            if _norm_symbol(q) not in {_norm_symbol(o) for o in out}:
                out.append(q)
    return out[:8]


def _boxed_texts(steps: list[Any]) -> list[str]:
    """The texts of the elements boxed by the steps (beats and solutions)."""
    out: list[str] = []
    for st in steps:
        raw = _dump(st)
        beats = list(raw.get("beats") or [])
        q = raw.get("question")
        if isinstance(q, dict):
            beats += q.get("solution") or []
        ids = set(_boxes(beats))
        for b in beats:
            for a in (b.get("do") or []) if isinstance(b, dict) else []:
                el = a.get("el") if isinstance(a, dict) and a.get("do") == "draw" else None
                if isinstance(el, dict) and el.get("id") in ids:
                    text = el.get("tex") or el.get("text") or ""
                    if isinstance(text, str):
                        out.append(text)
    return out


def _shows(quantity: str, text: str) -> bool:
    """A boxed text gives the quantity a result (« V(X) = 2,91 », « x = −5 », « P ≈ 16 N »,
    « le poids … »)."""
    if quantity in _NAMED:
        if re.search(rf"\b{quantity}\b", text.casefold()):
            return True
        quantity = _NAMED[quantity]
    norm = _norm_symbol(text)
    sym = re.escape(_norm_symbol(quantity))
    pattern = rf"(?<![A-Za-z0-9]){sym}(?:[A-Za-z0-9]{{0,4}})?(?:=|≈|approx|≃)"
    return re.search(pattern, norm) is not None


def _asks(quantity: str, steps: list[Any]) -> bool:
    """A question of the steps asks for the quantity (« Que vaut x ? »): its answer is the
    student's, then boxed by the code (`fil._with_result`)."""
    sym = _norm_symbol(_NAMED.get(quantity, quantity))
    for st in steps:
        q = _dump(st).get("question")
        if not isinstance(q, dict) or not isinstance(q.get("ask"), str):
            continue
        kind = (q.get("answer") or {}).get("type") if isinstance(q.get("answer"), dict) else None
        if kind not in ("number", "expr"):
            continue
        ask = q["ask"]
        if quantity in _NAMED and re.search(rf"\b{quantity}\b", ask.casefold()):
            return True
        words = [_norm_symbol(w) for w in re.split(r"[\s,;:?!.]+|\$", ask)]
        if sym in words or any(w.startswith(sym + "=") for w in words):
            return True
    return False


def _covered(quantity: str, texts: list[str], steps: list[Any]) -> bool:
    return any(_shows(quantity, t) for t in texts) or _asks(quantity, steps)


def end_step(plan: list[PlanItem]) -> str | None:
    """The last step before « À retenir » (the last step when there is none)."""
    mains = [p for p in plan if not _mini(p.id)]
    if len(mains) < 2:
        return None
    return mains[-2].id if is_retenir(mains[-1]) else mains[-1].id


def unboxed(plan: list[PlanItem], statement: str, steps: list[Any], step: Any) -> list[str]:
    """At the step before « À retenir », the quantities asked by the statement that no boxed
    result shows yet ([] at other steps)."""
    if _dump(step).get("id") != end_step(plan):
        return []
    texts = _boxed_texts(steps)
    return [q for q in asked_quantities(statement) if not _covered(q, texts, steps)]


def unknowns_error(step_id: Any, missing: list[str]) -> str:
    return (
        f"unknowns: step `{step_id}` ends the exercise before « À retenir »: the statement asks"
        f" for {', '.join(missing)}, with no boxed result yet. Write each one « grandeur ="
        " valeur » (with its unit) and box it (`box`) in this step"
    )


def unknowns_note(plan: list[PlanItem], statement: str, steps: list[Any], expect: str) -> str:
    """The step written next is the last before « À retenir »: the quantities left to box."""
    if expect != end_step(plan):
        return ""
    texts = _boxed_texts(steps)
    left = [q for q in asked_quantities(statement) if not _covered(q, texts, steps)]
    if not left:
        return ""
    return (
        "Dernière étape avant « À retenir » : l'énoncé demande encore "
        + ", ".join(left)
        + " : écris chacun « grandeur = valeur » (avec son unité) et encadre-le (`box`)."
    )
