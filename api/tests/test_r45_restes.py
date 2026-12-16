"""R45: three leftovers.

1. JSON « Expecting ',' delimiter » not repaired (bench Haiku of 14/12, a step of the tank): the
   tolerant repair reads a closing bracket too many or of the wrong kind, an object or a list
   left open, a quote before a comma; an answer still unreadable is asked again once, as it was.
2. The level guessed « lycée » for a statement of higher education: the order of
   `rappels.leveled`, the model's own words (« sup »), the vocabulary of higher education.
3. « Je ne sais pas » and a question typed during a step keep the step prepared: only the
   take-up (or the mini-step) is written.
No real call: scripted and simulated models only.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from app.generation import demandes, rappels
from app.generation.extract import extract_json_fixed
from app.generation.fil import Event, FilGenerator, FilSession
from app.generation.niveau import stated_level
from app.generation.prompts import LessonRequest
from app.generation.repair import (
    INNER_QUOTE,
    MISSING_CLOSE,
    STRAY_CLOSE,
    WRONG_CLOSE,
    repair_json,
)
from app.providers.simulated import ScriptedLLM
from app.scenario.models import Header
from app.scenario.niveaux import level_of
from tests.test_fil import started
from tests.test_generation import HAIKU, dumps, limited
from tests.test_q5_remediation import COMPUTE, S1, S2, S3, _header, _lesson, _start

ROOT = Path(__file__).parents[2]
CONTENU = ROOT / "docs" / "recette" / "contenu"
TANK = CONTENU / "archives" / "visuel-2026-12-14" / "haiku-q10" / "visuel-cuve.scenario.json"

# --- 1. the JSON --------------------------------------------------------------------------------


def _tank() -> list[dict]:
    return json.loads(TANK.read_text("utf-8"))["steps"]


def _once(text: str, old: str, new: str) -> str:
    assert old in text, old
    return text.replace(old, new, 1)


def _error(text: str) -> str:
    with pytest.raises(json.JSONDecodeError) as err:
        json.loads(text)
    return err.value.msg


def test_the_tank_step_with_a_bracket_too_many_is_repaired() -> None:
    """The case of the bench: « Expecting ',' delimiter » where no comma is missing (a closing
    bracket too many shifts everything after it); it was left to the model."""
    for step in _tank():
        text = dumps({"step": step})
        broken = _once(text, '}, {"do"', '}}, {"do"')
        assert _error(broken) == "Expecting ',' delimiter"
        value, done = repair_json(broken)
        assert value == {"step": step} and done == [STRAY_CLOSE]
        assert extract_json_fixed(broken)[0] == {"step": step}


def test_the_other_slips_of_brackets_are_repaired_on_the_tank() -> None:
    step = next(s for s in _tank() if s.get("question", {}).get("hints"))
    text = dumps({"step": step})
    # a closing bracket of the wrong kind (the list of a beat closed like an object)
    wrong = _once(text, ']}, {"say"', '}}, {"say"')
    assert _error(wrong) == "Expecting ',' delimiter"
    assert repair_json(wrong) == ({"step": step}, [WRONG_CLOSE])
    # an object left open before the next element of its list
    opened = _once(text, '}, {"do"', ', {"do"')
    assert repair_json(opened) == ({"step": step}, [MISSING_CLOSE])
    # a list left open before the next key of its object
    hints = _once(text, '], "solution"', ', "solution"')
    assert _error(hints) == "Expecting ',' delimiter"
    assert repair_json(hints) == ({"step": step}, [MISSING_CLOSE])
    # brackets not closed at the end of the stream
    cut = text.rstrip("}]")
    assert cut != text and repair_json(cut) == ({"step": step}, [MISSING_CLOSE])
    # every comma of the step, missing in turn (S08o: still repaired)
    commas = [m.start() for m in re.finditer(r'(?<=[\]}"\d]), (?=[\[{"])', text)]
    assert len(commas) > 20
    for at in commas[::3]:
        value, done = repair_json(text[:at] + text[at + 1 :])
        assert value == {"step": step} and done == ["missing comma added"], text[at - 30 : at + 30]


def test_the_reading_with_the_fewest_repairs_is_kept() -> None:
    # one bracket too many: left out (never a list closed, then two brackets left out)
    assert repair_json('{"a": [{"b": 1}}, {"c": 2}]}') == (
        {"a": [{"b": 1}, {"c": 2}]},
        [STRAY_CLOSE],
    )
    # one bracket missing: added (never the next one left out)
    assert repair_json('{"a": [{"b": 1], "c": 2}') == ({"a": [{"b": 1}], "c": 2}, [MISSING_CLOSE])
    assert repair_json('{"a": [1, 2}') == ({"a": [1, 2]}, [MISSING_CLOSE])
    assert repair_json('{"a": {"b": [1, 2}}}') == ({"a": {"b": [1, 2]}}, [WRONG_CLOSE])
    assert repair_json('{"a": 1}}') == ({"a": 1}, [STRAY_CLOSE])
    # a quote inside a text, before a comma or a colon that announce no key
    assert repair_json('{"say": "Il dit "oui", puis il part.", "do": []}') == (
        {"say": 'Il dit "oui", puis il part.', "do": []},
        [INNER_QUOTE],
    )
    assert repair_json('{"text": "Le "volume" : V", "id": "t"}') == (
        {"text": 'Le "volume" : V', "id": "t"},
        [INNER_QUOTE],
    )
    assert repair_json('{"a": "x", "b": 1') == ({"a": "x", "b": 1}, [MISSING_CLOSE])


@pytest.mark.parametrize(
    "text",
    [
        '{"a": "cut',  # a cut string: the text is missing
        '{"a" 1}',  # a missing colon
        '{"x": 100 + 20}',  # a calculation: never evaluated
        '{"a": __import__("os")}',  # code: never run
    ],
)
def test_what_stays_unreadable(text: str) -> None:
    assert repair_json(text) is None


def test_a_long_broken_answer_is_read_in_a_few_scans(monkeypatch) -> None:
    from app.generation import repair

    scans = 0
    scan = repair._scan

    def counted(text: str, picks: tuple[int, ...]):
        nonlocal scans
        scans += 1
        return scan(text, picks)

    monkeypatch.setattr(repair, "_scan", counted)
    text = dumps({"steps": _tank()})
    broken = text.replace('}, {"do"', '}}, {"do"')  # every act with a bracket too many
    assert repair_json(broken) is None or scans <= repair.MAX_RUNS
    assert scans <= repair.MAX_RUNS


async def test_a_step_repaired_by_the_code_costs_no_call() -> None:
    broken = _once(dumps({"step": S2}), '"question"', '"question"').replace("]}", "]}}", 1)
    assert _error(broken)
    g, session, llm = await _lesson([dumps({"header": _header(), "steps": [S1]}), broken])
    out = await g.next_step(session, "s1", [])
    assert out["step"]["id"] == "s2" and len(llm.requests) == 2
    assert [r.outcome for r in g.records if r.step == "s2"] == ["valide"]


async def test_a_step_still_unreadable_is_asked_again_once_as_it_was() -> None:
    cut = dumps({"step": S2})[:200]  # the stream stopped inside a text
    assert repair_json(cut) is None
    g, session, llm = await _lesson(
        [dumps({"header": _header(), "steps": [S1]}), cut, dumps({"step": S2})]
    )
    out = await g.next_step(session, "s1", [])
    assert out["step"]["id"] == "s2"
    first, again = llm.requests[1], llm.requests[2]
    # the same request: the faulty JSON never joins the conversation, nothing to mend
    assert [m.content for m in again.messages] == [m.content for m in first.messages]
    assert [r.outcome for r in g.records if r.step == "s2"] == ["illisible", "valide"]


async def test_unreadable_again_fails_without_a_fallback_model() -> None:
    """Asked again once only. R47 (decision of 15/12): a second unreadable answer is never
    mended with its place (`⟦ici⟧`): the fallback model (tests/test_r47_fil.py), none here."""
    one, two = dumps({"step": S2})[:200], dumps({"step": S2})[:310]
    g, session, llm = await _lesson(
        [dumps({"header": _header(), "steps": [S1]}), one, two, dumps({"step": S2})]
    )
    out = await g.next_step(session, "s1", [])
    assert out["type"] == "error", out
    assert len(llm.requests) == 3  # the start, the step, the step asked again: no mend
    assert not any("⟦ici⟧" in m.content for r in llm.requests for m in r.messages)


# --- 2. the level -------------------------------------------------------------------------------


def _statements(name: str) -> list[tuple[str, str, str]]:
    """(id, level asked, statement) of a table of statements of the bench."""
    out = []
    for line in (CONTENU / name).read_text("utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.startswith("|") and len(cells) >= 5 and cells[0] not in ("id", "---"):
            out.append((cells[0], cells[2], cells[4]))
    return out


VISUEL = _statements("ENONCES-VISUEL.md")
ALL = [*VISUEL, *_statements("ENONCES-Q2.md"), *_statements("ENONCES-Q7.md")]
SUP = ("prepa_bts_but", "licence", "master")


def _bare_header(niveau: str | None = None) -> Header:
    raw = {**_header(), **({"niveau": niveau} if niveau else {})}
    return Header.model_validate(raw)


def test_the_statements_are_read() -> None:
    assert [i for i, _, _ in VISUEL] == [
        "visuel-cone",
        "visuel-cuve",
        "visuel-voiture",
        "visuel-derivee",
        "visuel-ressort",
        "visuel-rag",
    ]
    assert len(ALL) >= 30


@pytest.mark.parametrize(("name", "asked", "statement"), VISUEL, ids=[v[0] for v in VISUEL])
def test_the_level_of_the_visual_statements(
    name: str, asked: str, statement: str, monkeypatch
) -> None:
    monkeypatch.setattr(rappels, "ASK_LEVEL", True)  # turned off for the tests (conftest)
    request = LessonRequest(statement, "exercise")
    # the model says nothing: never « lycée » for the vocabulary of higher education
    header, source, _ = rappels.leveled(_bare_header(), request)
    if name in ("visuel-ressort", "visuel-rag"):
        assert (header.niveau, source) == ("licence", "devine")
        assert not rappels.level_missing(_bare_header(), request)
    else:
        # nothing in the words (the tank too: only its tools show its level): the model is
        # asked once (Q11), then « lycée » by default
        assert (header.niveau, source) == ("lycee", "defaut")
        assert rappels.level_missing(_bare_header(), request)
    # the model says its level: kept, whatever the words; R47 (decision of 15/12): but
    # « lycée » against the vocabulary of higher education: the vocabulary wins
    for said in ("lycee", *SUP):
        header, source, line = rappels.leveled(_bare_header(said), request)
        if said == "lycee" and name in ("visuel-ressort", "visuel-rag"):
            assert (header.niveau, source) == ("licence", "devine") and "contre" in line
        else:
            assert (header.niveau, source, line) == (said, "modele", "")
    # the student's level first
    for given, level in (("L2", "licence"), ("Terminale", "lycee")):
        asked_by = LessonRequest(statement, "exercise", given)
        header, source, _ = rappels.leveled(_bare_header("master"), asked_by)
        assert (header.niveau, source) == (level, "eleve")


@pytest.mark.parametrize(("name", "asked", "statement"), ALL, ids=[v[0] for v in ALL])
def test_the_words_of_a_statement_never_give_the_wrong_level(
    name: str, asked: str, statement: str
) -> None:
    guess = rappels.guessed_level(statement)
    stated = stated_level(statement)
    if asked == "supérieur":
        assert stated is None, "a class of the lycée or the collège read in it"
        assert guess is None or guess in SUP
    else:
        assert guess is None, f"{asked}: read as higher education"
        assert stated in (None, {"collège": "college", "lycée": "lycee"}[asked])


def test_most_statements_of_higher_education_are_recognised() -> None:
    sup = [(i, s) for i, asked, s in ALL if asked == "supérieur"]
    missed = [i for i, s in sup if rappels.guessed_level(s) is None]
    assert missed == ["visuel-cuve"]  # nothing but its tools: the model says it


@pytest.mark.parametrize(
    ("statement", "level"),
    [
        ("Étudier la convergence de l'intégrale généralisée de 1/t² sur [1, +∞[.", "licence"),
        ("Algèbre linéaire : montrer que F est un sous-espace vectoriel de R³.", "licence"),
        ("Trouver les valeurs propres de la matrice A.", "licence"),
        ("Comment fonctionne un RAG ?", "licence"),
        ("C'est quoi un embedding ?", "licence"),
        ("la transformée de Fourier intuitivement", "licence"),
        ("L2 maths : diagonaliser la matrice A", "licence"),
        ("Résoudre x² − 5x + 6 = 0.", None),
        ("la bobine L1 et le point M2", None),
        ("Calculer l'intégrale de x² entre 0 et 1.", None),
        ("la loi de Bernoulli et la loi binomiale", None),
        ("Il orage sur la route.", None),  # « rag » inside a word
    ],
)
def test_the_vocabulary_of_higher_education(statement: str, level: str | None) -> None:
    assert rappels.guessed_level(statement) == level


@pytest.mark.parametrize(
    "statement",
    [
        "Intégrales généralisées de première espèce : étudier la convergence.",
        "Je suis en première année de licence, exercice sur les matrices.",
        "Au bout d'une seconde, quelle est la vitesse de la balle ?",
        "Niveau bac+2 : établir la fonction de transfert.",
        "La loi de première espèce, puis celle de seconde espèce.",
    ],
)
def test_an_ordinal_a_duration_or_bac_plus_two_is_not_a_class(statement: str) -> None:
    assert stated_level(statement) is None
    header, source, _ = rappels.leveled(_bare_header("licence"), LessonRequest(statement, "notion"))
    assert (header.niveau, source) == ("licence", "modele")


def test_a_class_said_is_still_read() -> None:
    for said in ("je suis en seconde", "exercice de première", "on vient de commencer en 1re"):
        assert stated_level(said) == "lycee", said
    assert stated_level("classe de terminale") == "lycee"
    assert stated_level("Résoudre 3x = 6. Je suis en 4e") == "college"


@pytest.mark.parametrize(
    ("said", "level"),
    [
        ("sup", "licence"),
        ("supérieur", "licence"),
        ("Supérieur", "licence"),
        ("études supérieures", "licence"),
        ("post-bac", "licence"),
        ("supérieur (L2)", "licence"),
        ("prépa", "prepa_bts_but"),
        ("terminale", "lycee"),
        ("licence", "licence"),
    ],
)
def test_the_model_may_say_the_level_in_its_words_and_it_is_kept(said: str, level: str) -> None:
    assert level_of(said) == level
    header = _bare_header(said)
    assert header.niveau == level
    # kept: neither the guess nor the default replaces it
    request = LessonRequest("Une cuve cylindrique couchée se remplit à 0,2 m³/min.", "exercise")
    kept, source, line = rappels.leveled(header, request)
    assert (kept.niveau, source, line) == (level, "modele", "")
    assert not rappels.level_missing(header, request)


def test_a_level_that_names_none_is_still_refused() -> None:
    with pytest.raises(ValueError):
        _bare_header("n'importe")
    assert _bare_header().niveau is None
    assert "`licence`, never" in rappels.LEVEL_MISSING and "jamais `lycee`" in rappels.FIL_RAPPELS


# --- 3. « Je ne sais pas », a question typed: the prepared step is kept ---------------------------

SAIS_PAS = [Event("s2", "indice"), Event("s2", "ne_sais_pas"), Event("s2", "solution")]
BACK = {
    "reprise": [
        {
            "say": "On repart de ce qu'on cherche : garder l'égalité entre les deux membres.",
            "do": [
                {
                    "do": "draw",
                    "el": {
                        "type": "text",
                        "id": "rp_bal",
                        "text": "Balance : même geste des deux côtés",
                    },
                }
            ],
        },
        {"say": "Pense à une balance : ce qu'on retire d'un plateau, on le retire de l'autre."},
    ]
}


async def test_je_ne_sais_pas_keeps_the_prepared_step_and_writes_the_take_up_alone() -> None:
    g, session, llm = await _lesson([*_start(), dumps(BACK)])
    await g.next_step(session, "s1", [])
    prepared = await g.next_step(session, "s2", [])  # s3 written while s2 plays (R42)
    assert prepared["step"]["id"] == "s3"
    calls = len(llm.requests)
    out = await g.next_step(session, "s2", SAIS_PAS)
    said = [b["say"] for b in out["step"]["beats"]]
    assert said[-2:] == [b["say"] for b in S3["beats"]]  # the prepared step, as it is
    assert said[0].startswith("On repart de ce qu'on cherche")
    assert out["step"]["question"]["ask"] == COMPUTE["ask"]
    assert session.discarded == 0 and out["rewritten"]
    # one short call: the take-up alone, never the step again
    assert len(llm.requests) == calls + 1
    assert [r.attempt for r in g.records if r.step == "s3"][-1] == "s3:remediation"
    asked = llm.requests[-1].messages[-1].content
    assert "« Je ne sais pas », après 1 indice" in asked and "telle quelle" in asked
    assert "Tu as répondu" not in asked  # nothing to quote
    # the same events again: nothing written again
    again = await g.next_step(session, "s2", SAIS_PAS)
    assert len(llm.requests) == calls + 1 and again["step"] == out["step"]


async def test_a_take_up_after_je_ne_sais_pas_never_asks_for_a_quote() -> None:
    plain = {"reprise": [{"say": "Une balance garde son équilibre si on agit des deux côtés."}]}
    g, session, llm = await _lesson([*_start(), dumps(plain)])
    await g.next_step(session, "s1", [])
    await g.next_step(session, "s2", [])
    out = await g.next_step(session, "s2", [Event("s2", "ne_sais_pas")])
    said = [b["say"] for b in out["step"]["beats"]]
    assert said[0] == plain["reprise"][0]["say"]
    assert not any("tu as répondu" in s.lower() for s in said)
    assert [r.outcome for r in g.records if r.attempt == "s3:remediation"] == ["valide"]


async def test_a_wrong_answer_then_je_ne_sais_pas_quotes_the_answer() -> None:
    quoted = {
        "reprise": [{"say": "Tu as répondu diviser par 3 : un seul membre, l'égalité casse."}]
    }
    g, session, llm = await _lesson([*_start(), dumps(quoted)])
    await g.next_step(session, "s1", [])
    await g.next_step(session, "s2", [])
    events = [Event("s2", "reponse", "Diviser par 3", False, "faux"), Event("s2", "ne_sais_pas")]
    out = await g.next_step(session, "s2", events)
    assert session.discarded == 0
    assert "erreur prévue « Diviser par 3 »" in llm.requests[-1].messages[-1].content
    assert any("Tu as répondu diviser par 3" in b["say"] for b in out["step"]["beats"])


async def test_a_take_up_that_cannot_be_written_leaves_the_prepared_step() -> None:
    g, session, _ = await _lesson([*_start(), "pas du JSON", "toujours pas"])
    await g.next_step(session, "s1", [])
    await g.next_step(session, "s2", [])
    out = await g.next_step(session, "s2", [Event("s2", "ne_sais_pas")])
    assert [b["say"] for b in out["step"]["beats"]] == [b["say"] for b in S3["beats"]]
    assert session.discarded == 0


async def test_a_question_typed_about_the_lesson_keeps_the_prepared_step() -> None:
    g, session, _ = await started()
    prepared = await g.next_step(session, "s1", [])  # s2 prepared while s1 plays
    assert prepared["step"]["id"] == "s2"
    text = "Pourquoi le réservoir se remplit moins vite en haut ?"
    out = await g.ask(session, "s1", text, [])
    assert out["type"] == "step" and out["step"]["id"] == "q1"
    assert [p["id"] for p in out["plan"]][:3] == ["s1", "q1", "s2"]
    assert session.discarded == 0
    calls = len(g.records)
    # the browser sends the question with the next call: the step prepared comes back at once
    nxt = await g.next_step(session, "q1", [Event("s1", "question", text)])
    assert nxt["step"]["id"] == "s2" and not nxt["rewritten"]
    assert nxt["step"]["beats"] == prepared["step"]["beats"]
    assert len(g.records) == calls and session.discarded == 0


async def test_a_question_on_another_subject_goes_the_old_way() -> None:
    g, session, _ = await started()
    await g.next_step(session, "s1", [])
    text = "C'est quoi la capitale de l'Australie ?"
    out = await g.ask(session, "s1", text, [])
    assert out["step"]["id"] == "q1" and session.discarded == 1  # thrown away, as before
    calls = len(g.records)
    nxt = await g.next_step(session, "q1", [Event("s1", "question", text)])
    assert nxt["step"]["id"] == "s2" and len(g.records) > calls  # written after the answer


def test_what_is_another_subject() -> None:
    lesson = "Un réservoir conique se remplit d'eau. Volume du cône, débit, hauteur de l'eau."
    for about in (
        "Pourquoi ?",
        "Pourquoi un cône ?",
        "Je n'ai pas compris ce passage, tu peux répéter plus lentement ?",
        "Pourquoi on divise par 3 ?",
        "D'où vient la formule du volume ?",
        "Et si le débit doublait ?",
    ):
        assert not demandes.off_subject(about, lesson), about
    for other in (
        "C'est quoi la capitale de l'Australie ?",
        "Tu préfères le football ou le rugby ?",
    ):
        assert demandes.off_subject(other, lesson), other


def test_nothing_real_is_called() -> None:
    src = (ROOT / "api" / "app" / "generation" / "repair.py").read_text("utf-8")
    assert not re.search(r"\b(eval|exec|compile|__import__)\s*\(", src)
    assert isinstance(limited(ScriptedLLM()), object) and HAIKU.provider
    assert FilGenerator and FilSession
