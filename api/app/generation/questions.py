"""R7 (DECISIONS 10/12 10 h 27, test of 10/12 point 54): one short question per step in the
« Je participe » mode, the introduction and « À retenir » excepted; none in « J'écoute ».
Q12: in a notion, the first question at step 2 at the latest, then one every 2 steps at least
(`stops_error`: the plan refused once, then `with_stops`).

The code sets the kind of each step of the plan (no call: the plan is fixed, not refused) and
checks each step written: a step without its question, a genre given twice in a row, a question
too long or judged only by the model when the code could judge it is refused and repaired, like
`too_few_figures`. Four genres, varied: predict what comes next, a small calculation or
application on the example, a quick 3-choice MCQ, complete the board (a missing word or number).
"""

from __future__ import annotations

import re
import unicodedata

from app.scenario.models import GENRES, PlanItem, Question, Step

GENRE_NAMES = {
    "predire": "prédire la suite",
    "calcul": "petit calcul ou application",
    "qcm": "QCM rapide à trois choix",
    "completer": "compléter le tableau",
    "methode": "question de méthode (« À ton avis, on fait quoi ? »)",
}
# Q4 (DECISIONS 12/12 22 h, point 5): « never the same genre twice in a row » only for these
NO_REPEAT = ("qcm", "predire")
ASK_MAX = 200  # characters: one short sentence, answered in a few seconds
SOLUTION_MAX = 2  # beats of the solution: short (the step goes on after it)
# Q11 (bench Haiku of 14/12 18 h): beats of a solution not counted in SOLUTION_MAX, at most so
# many: the transition that announces the next step (Q7 asks it in the last beat of the
# solution) and a reminder, an intuition or « À retenir » (Q9, Q3) said there anyway
SOLUTION_ASIDES = 2
QCM_CHOICES = 3
_MINI = r"q\d+t?"


def _mini(step_id: str) -> bool:
    return re.fullmatch(_MINI, step_id) is not None


def _bases_min() -> int:
    from app.generation.pedagogie import BASES_MIN

    return BASES_MIN


def example_index(count: int) -> int:
    """Q7 (« les bases d'abord »): the index of the example in a notion's plan of `count` steps
    (mini-steps aside): 2 from `pedagogie.BASES_MIN` steps on (bases, schema, example), else 1
    (bases, then the schema with its example)."""
    from app.generation.pedagogie import BASES_MIN

    return 2 if count >= BASES_MIN else 1


def exempt(
    plan: list[PlanItem], step_id: str, every: bool = False, example_first: bool = False
) -> bool:
    """The introduction (first step of the plan) and « À retenir » (the last step, or a step
    titled so) never get a question; mini-steps neither (answers to the student). E2: `every`
    (the mock exam): a question on every step of the plan. Q3 (DECISIONS 12/12 20 h 30):
    `example_first` (a notion): the student is made to search only once an example was done,
    so the step after the introduction (the example) asks nothing either; Q7: in a plan of
    bases, schema and example, neither do the schema and the example. Q12 (essai du 15/12,
    point 12: no question in 4 steps of a notion): the first question at step 2 at the latest
    (the schema ends on a short question: predict, choose, complete a box), so only the
    example of a plan of bases, schema and example apart (step 3) explains."""
    ids = [p.id for p in plan if not _mini(p.id)]
    if step_id not in ids:
        return True
    if every:
        return False
    if step_id in (ids[0], ids[-1]):
        return True
    if example_first and len(ids) >= _bases_min() and step_id == ids[example_index(len(ids))]:
        return True  # Q12: only the example of a plan of bases, schema and example apart
    item = next(p for p in plan if p.id == step_id)
    return "retenir" in item.title.casefold()


def with_questions(
    plan: list[PlanItem],
    done: set[str],
    openers: set[str] | frozenset[str] = frozenset(),
    every: bool = False,
    example_first: bool = False,
) -> list[PlanItem]:
    """The plan of the « Je participe » mode: a question on every step but the exempt ones
    (steps already written kept as they are). R8 (point 6): `openers`, the first step of
    another notion taken during the lesson, is an explanation too (the questions start again
    at the step after it). Q3: `example_first` (a notion): the example step explains too."""
    out = []
    for p in plan:
        if p.id not in done and not _mini(p.id):
            explain = exempt(plan, p.id, every, example_first) or (p.id in openers and not every)
            kind = "explain" if explain else "question"
            p = p.model_copy(update={"kind": kind}) if p.kind != kind else p
        out.append(p)
    return out


# --- Q12: the stops of a notion in « Je participe » ---------------------------------------------

STOPS_GAP = 1  # main steps in a row without a question, at most (a question every 2 steps)
STOPS_FIRST = 2  # the first question at this step of the plan at the latest (1-based)


def _gaps(
    plan: list[PlanItem], done: set[str] | frozenset[str], openers: set[str] | frozenset[str]
) -> list[str]:
    """The steps of the plan (mini-steps aside) where the stops of a notion fail: the first
    question after step 2, or a second main step in a row without a question. The closing
    steps (« À retenir », the last step of the plan) are not counted: they neither ask nor
    break the count. A step already written is never at fault; another notion's first step
    (R8, `openers`) starts the count again (it explains, the step after it asks)."""
    mains = [p for p in plan if not _mini(p.id)]
    if len(mains) < 3:
        return []
    out: list[str] = []
    run = 0  # main steps in a row without a question
    for k, p in enumerate(mains):
        if p.kind == "question":
            run = 0
            continue
        if k == len(mains) - 1 or "retenir" in p.title.casefold():
            continue
        run = 1 if p.id in openers else run + 1
        if p.id in done:
            continue
        late = k + 1 == STOPS_FIRST and not any(m.kind == "question" for m in mains[:k])
        if run > STOPS_GAP or late:
            out.append(p.id)
    return out


def stops_error(
    plan: list[PlanItem],
    done: set[str] | frozenset[str] = frozenset(),
    openers: set[str] | frozenset[str] = frozenset(),
) -> str:
    """Q12: the error of the plan of a notion in « Je participe » (kinds already set), '' if
    none: a question at step 2 at the latest, then at least one every 2 steps."""
    bad = _gaps(plan, done, openers)
    if not bad:
        return ""
    return (
        "stops_missing: mode « Je participe », a notion: the first question at step 2 at the"
        " latest, then at least one question every 2 steps (never 2 steps in a row that only"
        " explain). Steps at fault: " + ", ".join(f"`{s}`" for s in bad) + ". Give them a short"
        " question (`kind` `question`: predict, choose, complete a box of the schema, at the"
        " student's level)"
    )


def with_stops(
    plan: list[PlanItem],
    done: set[str] | frozenset[str] = frozenset(),
    openers: set[str] | frozenset[str] = frozenset(),
) -> tuple[list[PlanItem], list[str]]:
    """Q12, the last resort (after one refusal): the steps at fault become `question` (never
    the first step of the plan); the plan and the ids changed."""
    mains = [p.id for p in plan if not _mini(p.id)]
    edge = {mains[0]} if mains else set()
    out = list(plan)
    changed: list[str] = []
    while True:
        bad = [s for s in _gaps(out, done, openers) if s not in edge]
        if not bad:
            return out, changed
        out = [p.model_copy(update={"kind": "question"}) if p.id == bad[0] else p for p in out]
        changed.append(bad[0])


def genre_of(question: Question | None) -> str | None:
    """The genre written by the model, else the one its answer shows (3 choices: an MCQ, other
    choices: a prediction, a number or an expression: a calculation, a word: completing)."""
    if question is None:
        return None
    if question.genre:
        return question.genre
    kind = question.answer.type
    if kind == "choice":
        return "qcm" if len(question.choices or []) == QCM_CHOICES else "predire"
    if kind in ("number", "expr"):
        return "calcul"
    return "completer"


def last_genre(steps: list[Step]) -> str | None:
    """The genre of the last question asked (steps in order)."""
    for step in reversed(steps):
        if step.question is not None and not _mini(step.id):
            return genre_of(step.question)
    return None


def with_genre(step: Step) -> Step:
    """The step with the genre of its question written (found by the code if missing)."""
    q = step.question
    if q is None or q.genre:
        return step
    genre = genre_of(q)
    return step.model_copy(update={"question": q.model_copy(update={"genre": genre})})


def with_declared_genre(plan: list[PlanItem], step: Step) -> Step:
    """Q4: a step the plan declares a question of method whose question already is one in form
    (a choice of 3 approaches, not numbers) but is labelled otherwise (`qcm`, none): labelled
    `methode` by the code, never refused for its label."""
    q = step.question
    item = next((p for p in plan if p.id == step.id), None)
    if q is None or getattr(item, "genre", None) != "methode" or q.genre == "methode":
        return step
    if q.genre not in (None, "qcm") or q.answer.type != "choice":
        return step
    if len(q.choices or []) != QCM_CHOICES or numeric_choices(q.choices or []):
        return step
    return step.model_copy(update={"question": q.model_copy(update={"genre": "methode"})})


_rx = re.compile  # patterns only (no Python evaluation anywhere)
_SPLIT = _rx(r"(?<=[.!?…])\s+(?=[A-ZÀ-Ý«])")
_NUMBERS = _rx(r"\d+(?:[.,]\d+)?")


def shorter_ask(step: Step) -> tuple[Step, str]:
    """R28 (essai du 12/12: an `ask` of more than 200 characters refused, a new call): a
    question too long, made of several sentences, is cut by the code to its last sentence,
    the question itself, when that one fits and every number of the sentences left out is
    already said or written in the step (nothing of the data lost). Else unchanged (the model
    rewrites it, as before). Returns the step and the fix made ("" when none)."""
    q = step.question
    if q is None or (len(q.ask) <= ASK_MAX and _sentences(q.ask) <= 1):
        return step, ""
    parts = [p.strip() for p in _SPLIT.split(q.ask.strip()) if p.strip()]
    last = parts[-1] if parts else ""
    if len(parts) < 2 or not last.endswith("?") or len(last) > ASK_MAX or len(last.split()) < 3:
        return step, ""
    if _sentences(last) > 1:
        return step, ""
    dropped = " ".join(parts[:-1])
    dumped = step.model_dump(mode="json", exclude_none=True)
    dumped.pop("question", None)
    elsewhere = set(_NUMBERS.findall(str(dumped)))
    if not set(_NUMBERS.findall(dropped)) <= elsewhere | set(_NUMBERS.findall(last)):
        return step, ""
    fixed = step.model_copy(update={"question": q.model_copy(update={"ask": last})})
    return fixed, f"ask cut to its question ({len(q.ask)} → {len(last)} characters)"


def _sentences(text: str) -> int:
    """Sentences of a question (a decimal comma or « 0.5 » is not an end)."""
    ends = re.findall(r"[.!?…](?=\s+[A-ZÀ-Ý«]|\s*$)", text.strip())
    return max(1, len(ends))


def question_error(
    plan: list[PlanItem], previous: list[Step], step: Step, every: bool = False
) -> str:
    """The error of a step of the « Je participe » mode about its question, '' if none (E2:
    `every`, the mock exam: every step of the plan asks one)."""
    item = next((p for p in plan if p.id == step.id), None)
    if exempt(plan, step.id, every):
        return ""
    q = step.question
    if q is None and item is not None and item.kind == "explain" and not every:
        return ""  # R8 (point 6): the code made it an explanation (another notion's first step)
    if q is None:
        return (
            f"question_missing: step `{step.id}` needs one short question (mode « Je participe »:"
            " a question per step, the introduction and « À retenir » excepted): `kind`"
            " `question` with `question.genre` among " + ", ".join(f"`{g}`" for g in GENRES)
        )
    genre = genre_of(q)
    errors = question_problems(q, last_genre(previous), _next_title(plan, step.id))
    declared = getattr(item, "genre", None)
    if item is not None and declared == "methode" and item.kind == "question" and not every:
        if genre != "methode":  # Q4: the question of method declared in the plan
            errors.insert(
                0,
                "the plan declares this step a question of method: `question.genre`"
                " `methode`, « À ton avis, on fait quoi ? » with 3 approaches (`choice`), the"
                " wrong ones frequent wrong approaches, asked before the method is on the board",
            )
    if not errors:
        return ""
    return f"question_rule: step `{step.id}` ({genre}): " + "; ".join(errors)


def question_problems(q: Question, before: str | None, next_title: str = "") -> list[str]:
    """What breaks the R7 rule in a question, the genre of the last question being `before`
    (`next_title`: the title of the next step of the plan, for the transition of Q11)."""
    genre = genre_of(q)
    errors = []
    if genre == before and genre in NO_REPEAT:  # Q4: two `calcul` in a row allowed
        others = ", ".join(f"`{g}`" for g in GENRES if g != before)
        errors.append(
            f"the previous question was `{before}` too: never two `{before}` in a row,"
            f" take {others}"
        )
    if genre in ("predire", "completer") and q.answer.type == "number":
        errors.append(  # Q4: a number to compute is a `calcul`, never a guess or a blank
            f"a number to compute is a `calcul` (`number` answer, its `expr`), never a `{genre}`"
        )
    if genre == "methode" and (q.answer.type != "choice" or len(q.choices or []) != QCM_CHOICES):
        errors.append(
            f"a `methode` is a `choice` answer with exactly {QCM_CHOICES} approaches (the right"
            " one and two frequent wrong ones), never a value"
        )
    if genre == "qcm" and (q.answer.type != "choice" or len(q.choices or []) != QCM_CHOICES):
        errors.append(f"a `qcm` is a `choice` answer with exactly {QCM_CHOICES} short choices")
    if genre == "calcul" and q.answer.type not in ("number", "expr"):
        errors.append("a `calcul` expects a `number` or an `expr` answer (judged by the code)")
    if q.answer.type == "text" and (genre != "completer" or len(q.answer.criteria) > 1):
        errors.append(
            "a free-text answer only for `completer`, with the missing word as its one"
            " criterion; otherwise a `number`, an `expr` or a `choice` (judged by the code)"
        )
    if len(q.ask) > ASK_MAX or _sentences(q.ask) > 1:
        errors.append(f"`ask` is one short sentence ({ASK_MAX} characters at most)")
    long = solution_too_long(q, next_title)
    if long:
        errors.append(long)
    if q.answer.type == "choice" and numeric_choices(q.choices or []):
        errors.append(  # Q3: a calculation is never an MCQ (the bench of 12/12)
            "every choice is a number: a calculation is never an MCQ, ask it as a `calcul`"
            " with a `number` answer (its `expr` checked)"
        )
    return errors


# --- Q11: the solution stays short; its asides are not counted ---------------------------------

_ASIDE_HEAD = _rx(
    r"^\W*(?:pour\s+)?(?:rappel|rappelons|petit\s+rappel|a\s+retenir|retiens|retenons|"
    r"intuition|l'intuition|pourquoi\s+(?:ce|le|ca|cela|c'est))\b"
)
_ANNOUNCE = _rx(
    r"\b(?:etape\s+suivante|prochaine\s+etape|on\s+passe|passons|il\s+reste|reste\s+a|"
    r"place\s+a|direction|cap\s+sur|on\s+enchaine|a\s+suivre)\b"
)
_WORD4 = _rx(r"[a-z]{4,}")


def _flat(text: str) -> str:
    t = unicodedata.normalize("NFD", str(text).casefold().replace("’", "'"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _next_title(plan: list[PlanItem], step_id: str) -> str:
    ids = [p for p in plan if not _mini(p.id)]
    k = next((i for i, p in enumerate(ids) if p.id == step_id), None)
    return ids[k + 1].title if k is not None and k + 1 < len(ids) else ""


def _boxes(beat) -> bool:
    return any(getattr(a, "do", "") == "box" for a in beat.do)


def solution_aside(beat, last: bool = False, next_title: str = "") -> str:
    """Q11: what a beat of a solution is when it is not the solution itself: `rappel` (a
    reminder, an intuition, « À retenir », said first in the beat), `transition` (the last beat,
    nothing boxed, announcing the next step: its words, or 2 words of the next title); ''
    otherwise."""
    say = _flat(beat.say).strip()
    if _ASIDE_HEAD.search(say):
        return "rappel"
    if not last or _boxes(beat):
        return ""
    title = set(_WORD4.findall(_flat(re.sub(r"^\s*\d+\s*[).]\s*", "", next_title))))
    shared = title & set(_WORD4.findall(say))
    if _ANNOUNCE.search(say) or (title and len(shared) >= min(2, len(title))):
        return "transition"
    return ""


def solution_too_long(q: Question, next_title: str = "") -> str:
    """Q11: a solution longer than SOLUTION_MAX beats once its asides are set apart (the
    transition, a reminder, an intuition, « À retenir »: SOLUTION_ASIDES at most), '' if not."""
    beats = list(q.solution)
    if len(beats) <= SOLUTION_MAX:
        return ""
    kinds = [solution_aside(b, i == len(beats) - 1, next_title) for i, b in enumerate(beats)]
    asides = sum(1 for k in kinds if k)
    core = len(beats) - asides
    if core <= SOLUTION_MAX and asides <= SOLUTION_ASIDES:
        return ""
    return (
        f"the solution is short: {SOLUTION_MAX} beats at most (the typical error struck and "
        "refuted, then the right answer boxed; the transition to the next step may follow). A "
        "reminder of a tool goes in the beats before the question (the student needs it to "
        "answer); the intuition and « À retenir » go in the last step of the plan, never in a "
        "solution"
    )


_NUMERIC_CHOICE = _rx(
    r"^\s*(?:[A-Fa-f]\s*[.)]\s*)?[-−+]?\$?\s*\d[\d\s\u202f.,{}]*\$?\s*[^\s\d]{0,6}\s*$"
)


def numeric_choices(choices: list[str]) -> bool:
    """Q3: every choice of a question is a number (with a short unit at most): a calculation
    put as an MCQ (« 2 m/s », « 4 m/s », « 8 m/s »)."""
    return len(choices) >= 2 and all(_NUMERIC_CHOICE.match(c) for c in choices)


FIL_QUESTIONS_PLAN = (
    "Mode « Je participe » : **une question courte à chaque étape** du plan, sauf la 1re "
    "(introduction) et la dernière (« À retenir ») ; le code met les `kind` du plan et le "
    "complète (ta règle « 2 ou 3 questions » ne vaut pas ici). **Exercice** : sur le pas "
    'qui résiste (une sous-question), deux étapes : `"genre": "methode"` (« 2) À ton avis, '
    "on fait quoi ? »), puis l'étape où l'élève calcule ; au moins une par exercice. "
    "**Notion** : la 1re question **au plus tard à l'étape 2** (à la fin du schéma : "
    "prédire, choisir, compléter une case), puis **au moins une toutes les 2 étapes** "
    "(l'exemple de l'étape 3 en `explain`), au moins 3 questions (4 au supérieur) ; "
    "« À retenir » seulement en dernière étape. Chaque étape d'explication "
    'déclare son `objet` : `"nouveau:<id>"` (la figure qu\'elle crée) ou '
    '`"reprend:<id>"` (un nouveau dessin dans une figure déjà au tableau) ; l\'image fil '
    "rouge (étape 1 ou 2) est reprise dans au moins 2 étapes."
)
FIL_MOCK_PLAN = (
    "Examen blanc : **chaque étape du plan est une question type examen** (`kind` `question`, "
    "toutes) ; ni présentation, ni rappel de cours, ni « À retenir » ; le code met les `kind` "
    "du plan."
)
FIL_QUESTION_GENRE = (
    "Question de l'étape (mode « Je participe ») : **courte**, une phrase (200 caractères au "
    "plus), l'élève répond en quelques secondes ; la solution en 1 ou 2 temps (rappel d'outil "
    "**avant** la question ; intuition, « À retenir » : dernière étape). Écris "
    "`question.genre` : `predire` (prédire la suite **avant** que le tableau la montre ; "
    "`choice` à 2 ou 3 choix), `calcul` (calcul ou application sur l'exemple ; `number` ou "
    "`expr` ; **tout nombre à calculer**), `qcm` (QCM rapide : `choice` à **3** choix courts), "
    "`completer` (compléter le tableau : un mot manquant, écrit « … » au tableau ; `text` avec "
    "ce seul mot comme critère), `methode` (« À ton avis, on fait quoi ? » : `choice` à **3** "
    "démarches, les fausses étant des démarches fautives fréquentes, posée avant que la "
    "méthode soit au tableau). La solution part de l'**erreur la plus fréquente** à ce niveau "
    ": écrite, barrée (`strike`, seulement sur ce texte d'erreur), réfutée par une vraie raison "
    "(unité, ordre de grandeur, contre-exemple), puis la bonne réponse encadrée.{previous}"
    "{ways}"
)
# Q11 (bench of 14/12 18 h: « on pourrait penser » refused 4 times; the rule above gave it as
# THE way): the ways to bring the error, the next one not yet taken by the lesson suggested
ERROR_WAYS = (
    ("beaucoup d'eleves", "« Beaucoup d'élèves écrivent … »"),
    ("le piege", "« Le piège ici : … »"),
    ("et si on", "une question (« Et si on gardait r = 3 ? »)"),
    ("si on oublie", "« Si on oublie …, on trouve … »"),
    ("qu'est-ce qui cloche", "la ligne fausse, puis « Qu'est-ce qui cloche ? »"),
    ("", "la ligne fausse sans l'annoncer, puis ce qui ne colle pas"),
)
WAYS_NOTE = " Amène l'erreur autrement, par exemple {suggested}."
# P2 (feedback 93): the first question of a notion; Q12 (essai du 15/12, point 12): at step 2
# at the latest, on what the board just built (Q3 put it after the example: 4 steps silent)
FIRST_GENRE = (
    "C'est la 1re question de la leçon : **courte, au niveau de l'élève**, sur ce que le "
    "tableau vient de construire : prédire la suite du mécanisme (`predire`), choisir entre "
    "2 ou 3 propositions (`qcm`), ou compléter une case du schéma (`completer`)."
)


# P2 (method of the exercises, chat 11/12): an exercise asks the method before each step
# of the resolution, then the student computes, and checks the result at the end
METHOD_NOTE = (
    "Mon exercice : **sur le pas qui résiste, demande d'abord ce qu'on fait** (« À ton avis, "
    "on fait quoi ? », question de méthode, genre `methode` : « Pour enlever le −7, quelle "
    "opération fais-tu des deux côtés ? »), jamais la réponse en premier ; une fois la "
    "méthode trouvée, c'est l'élève qui fait le calcul (`calcul`) ; une erreur : corrige en "
    "disant pourquoi, puis il recalcule ; la dernière question lui fait **vérifier** le "
    "résultat. Entoure ou surligne au tableau l'élément déjà écrit sur lequel on agit (le "
    "−7), et coche (`tick`) la grande étape finie."
)


METHOD_AGAIN = "Mon exercice : la méthode demandée d'abord, puis le calcul fait par l'élève."


def first_question_note(previous: list[Step], exam: bool = False, exercise: bool = False) -> str:
    """P2: the rule told with a question step: in an exercise, the method asked before each
    step (`METHOD_NOTE`, every question); otherwise the first question of a lesson is a
    prediction (guessed before the board shows it). '' in the mock exam (`exam`: exam
    questions only) and for the next questions of a notion."""
    if exam:
        return ""
    first = last_genre(previous) is None
    if exercise:  # the whole rule once, then a reminder (the conversation keeps every message)
        return METHOD_NOTE if first else METHOD_AGAIN
    return FIRST_GENRE if first else ""


def genre_note(previous: list[Step]) -> str:
    """The genre rule told with a question step, the genre of the last question excluded (Q4:
    only `qcm` and `predire` are never repeated)."""
    before = last_genre(previous)
    ways = ways_note(previous)
    if before is None or before not in NO_REPEAT:
        return FIL_QUESTION_GENRE.format(previous="", ways=ways)
    others = ", ".join(f"`{g}`" for g in GENRES if g != before)
    return FIL_QUESTION_GENRE.format(
        previous=f" La question précédente était `{before}` : prends {others}.", ways=ways
    )


def ways_note(previous: list[Step]) -> str:
    """Q11: how to bring the typical error this time: the first way the lesson has not said yet
    (the others are in `tournures.FIL_TOURNURES`, told with the start). The openings already
    exhausted are told by `tournures.note`, with every step, before the model writes."""
    from app.generation import tournures

    said = " ".join(_flat(t) for t in tournures.said_texts(previous))
    fresh = [w for key, w in ERROR_WAYS if not key or key not in said]  # the last one: always
    return WAYS_NOTE.format(suggested=fresh[0])


# --- the code's judgement of a word to complete ------------------------------------------------

_ARTICLES = {"le", "la", "les", "l", "un", "une", "des", "du", "de", "d"}


def _words(text: str) -> list[str]:
    import unicodedata

    flat = unicodedata.normalize("NFKD", text.casefold().replace("’", "'"))
    flat = "".join(c for c in flat if not unicodedata.combining(c))
    return [w for w in re.findall(r"[a-z0-9]+", flat) if w not in _ARTICLES]


def word_found(question: Question, given: str) -> bool:
    """R7: a `completer` question whose one criterion is a short word (3 words at most) and an
    answer that says it (accents, case and articles apart): right, judged by the code. False
    when the code cannot say (another word: the model, a synonym may be right)."""
    if question.genre != "completer" or question.answer.type != "text":
        return False
    if len(question.answer.criteria) != 1:
        return False
    want = _words(question.answer.criteria[0])
    if not want or len(want) > 3:
        return False
    got = _words(given)
    n = len(want)
    return any(got[i : i + n] == want for i in range(len(got) - n + 1))
