"""S09b: a more reliable and cheaper reading.

1. LaTeX: the common notations of higher education are accepted (the two real messages of the
   measure of 02/12/2026), a few are converted, and a refused formula gets one more Haiku try
   with the error before Sonnet.
2. The text extracted by the code is never rewritten: the model cuts by markers; coverage
   control (a course note made by us, `fixtures/documents/notion-5-pages.pdf`, with the
   incomplete answer of the measure of 02/12/2026 reproduced on it); the
   escalation gets exactly the same pages; the correction is kept apart.
3. « Une notion » from a course document: its whole text is the source of the lesson.
No paid call: scripted / simulated models.
"""

import json
from pathlib import Path

import pytest

from app.entree.latex import convert
from app.entree.reading import (
    COVERAGE_MIN,
    Answer,
    Marks,
    Reader,
    cut,
    lesson_statement,
)
from app.generation.prompts import LessonRequest, lesson_message
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from app.scenario.tex import inline_formulas, tex_errors
from tests.test_s09 import (  # noqa: F401 - `client` is a fixture
    LONG,
    TWO_EXERCISES,
    _load,
    _start,
    _upload,
    client,
    pdf_with_text,
    png_with_text,
)

# R24: the test documents made by us (`fixtures/documents/fabriquer.py`, original content); the
# school files stay with Redouane in `docs/recette/entrees-locales/`, never committed
DOCUMENTS = Path(__file__).resolve().parent / "fixtures" / "documents"


def answer(exercises: list[dict], pages: list[dict] | None = None, doubt=False) -> str:
    return json.dumps(
        {
            "pages": pages or [],
            "exercises": [{"title": "Ex", "data": [], "figures": [], **e} for e in exercises],
            "doubt": {"flag": doubt, "reason": "flou" if doubt else ""},
        }
    )


def scripted(haiku: list[str], sonnet: list[str] = ()):
    reg = get_registry()
    h, s = ScriptedLLM(replies=list(haiku)), ScriptedLLM(replies=list(sonnet))
    main, backup = reg.get("haiku"), reg.get("sonnet-bas")
    return Reader(main, backup, lambda spec: h if spec is main else s), h, s


def photo_answer(text: str, **kw) -> str:
    return answer([{"start": text[:30]}], [{"page": 1, "text": text}], **kw)


# --- 1. LaTeX --------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "tex",
    [
        # the two real messages of the measure of 02/12/2026 (a TD extract, a course note)
        r"\Delta\theta_j \triangleq \frac{\partial J}{\partial \theta_j}",
        r"\text{Bias} \longleftrightarrow \text{Variance}",
        r"A \iff B \implies C \Rightarrow D \Leftrightarrow E \longrightarrow F",
        r"f : x \mapsto x^{\top} A x, \; X^{\intercal}",
        r"\lVert w \rVert + \lvert b \rvert",
        r"\boldsymbol{\theta} \in \mathbb{R}^n, \mathcal{L}(\mathbf{w}), \operatorname{Var}(X)",
        r"\hat{y} = \bar{x} + \tilde{z}",
        r"\nabla_\theta J \propto \partial f, a \approx b, y \sim \mathcal{N}(0, 1)",
        r"\forall x \in E, \exists y",
    ],
)
def test_common_notations_are_accepted(tex):
    assert tex_errors(tex) == ()


@pytest.mark.parametrize(
    "written,shown",
    [
        (r"$x \coloneqq 2$", "$x := 2$"),
        (r"$\argmin_\theta J$", r"$\operatorname*{argmin}_\theta J$"),
        (r"$\argmax_x f$", r"$\operatorname*{argmax}_x f$"),
        (r"$x \in \R$", r"$x \in \mathbb{R}$"),
        (r"$\bm{x}$", r"$\boldsymbol{x}$"),
        (r"$$a = b$$ puis \[c\]", "$a = b$ puis $c$"),
        (r"$\Rightarrow$", r"$\Rightarrow$"),  # \R is a whole command name only
    ],
)
def test_unknown_commands_are_converted(written, shown):
    out = convert(written)
    assert out == shown
    formulas, errors = inline_formulas(out)
    assert not errors and all(tex_errors(f) == () for f in formulas)


async def test_triangleq_no_longer_escalates():
    text = r"Exercise 7 : $\Delta\theta_j \triangleq \frac{\partial J}{\partial \theta_j}$"
    reader, h, s = scripted([photo_answer(text)])
    result = await reader.read(_load(png_with_text()))
    assert not result.escalated and not result.retried and len(s.requests) == 0
    assert result.reading.exercises[0].statement == text


async def test_refused_formula_gets_one_haiku_try_before_sonnet():
    bad = photo_answer(r"Calcule $\frac{1}{2$.")
    good = photo_answer(r"Calcule $\frac{1}{2}$.")
    reader, h, s = scripted([bad, good])
    result = await reader.read(_load(png_with_text()))
    assert result.retried and not result.escalated and len(s.requests) == 0
    assert result.reading.exercises[0].statement == r"Calcule $\frac{1}{2}$."
    retry = h.requests[1].messages
    assert retry[1].role == "assistant" and retry[1].content == bad
    assert "refusées" in retry[2].content and "frac" in retry[2].content
    assert [r.escalation_reason for r in result.records] == ["reprise:latex", ""]
    assert result.cost_usd > 0


# --- 2. the extracted text is never rewritten ---------------------------------------------------


async def test_extracted_text_goes_as_it_is():
    doc = _load(pdf_with_text(TWO_EXERCISES))
    assert doc.images == 0
    reader, h, _ = scripted(
        [answer([{"start": "Exercice 1 Une voiture"}, {"start": "Exercice 2 Une voiture roule"}])]
    )
    result = await reader.read(doc)
    one, two = result.reading.exercises
    assert one.statement == TWO_EXERCISES[0] and two.statement == TWO_EXERCISES[1]
    assert result.reading.coverage == 1.0
    message = h.requests[0].messages[0].content
    assert "Pages déjà en texte (extrait par le code, ne le recopie pas) : 1, 2" in message


def test_markers_are_found_despite_spaces_case_and_quotes():
    doc = _load(pdf_with_text(["Exercice 1\n" + LONG + "\nL'eau coule.\nFin du TD."]))
    raw = Answer(
        exercises=[Marks(start="EXERCICE  1 une voiture", end="l’eau   coule")],
    )
    reading = cut(doc, raw)
    assert reading.exercises[0].statement.endswith("L'eau coule.")
    assert reading.coverage < 1.0  # "Fin du TD." left out


INCOMPLETE = answer(  # as in the measure: page 3 only, cut at its end
    [
        {
            "title": "Chaîne de reconnaissance de chiffres",
            "start": "Figure 1 : chaîne de reconnaissance de chiffres",
            "end": "ce qui est pratique pour",
            "figures": ["Figure 1 : schéma de la chaîne de reconnaissance de chiffres."],
        }
    ]
)
COMPLETE = answer(
    [
        {
            "title": "Biais, variance et analyse d'erreur",
            "start": "Biais, variance et analyse des erreurs",
            "end": "pour ce qui compte vraiment.",
        }
    ]
)


def _notion_doc():
    return _load((DOCUMENTS / "notion-5-pages.pdf").read_bytes())


async def test_coverage_catches_the_lost_text_then_raw_text():
    doc = _notion_doc()
    reader, h, s = scripted([INCOMPLETE, INCOMPLETE])
    result = await reader.read(doc)
    reading = result.reading
    assert result.retried and not result.escalated and len(s.requests) == 0
    assert "couverture" in h.requests[1].messages[2].content or "côté" in (
        h.requests[1].messages[2].content
    )
    # S10c: the partial fallback keeps the model's block, the text it left out is kept too
    assert reading.fallback == "partiel" and reading.coverage >= COVERAGE_MIN
    text = "\n".join([reading.context, reading.course, reading.exercises[0].statement])
    assert "Biais, variance" in text and "reconnaissance de chiffres" in text
    assert "ce qui compte vraiment" in text


async def test_coverage_retry_that_succeeds():
    doc = _notion_doc()
    reader, h, _ = scripted([INCOMPLETE, COMPLETE])
    result = await reader.read(doc)
    first = result.records[0]
    assert first.outcome == "invalide" and first.escalation_reason == "reprise:couverture"
    reading = result.reading
    assert not reading.fallback and reading.coverage >= COVERAGE_MIN
    extracted = sum(len(p.text) for p in doc.pages if p.image is None or p.reason == "figure")
    assert len(reading.exercises[0].statement) >= 0.95 * extracted


async def test_escalation_gets_exactly_the_same_pages():
    doc = _notion_doc()
    reader, h, s = scripted([COMPLETE.replace('"flag": false', '"flag": true')], [COMPLETE])
    result = await reader.read(doc)
    assert result.escalated and result.reason == "doute"
    first, second = h.requests[0].messages[0], s.requests[0].messages[0]
    assert first.content == second.content and first.images == second.images
    assert len(first.images) == 1  # page 3 (figure), with its text kept


async def test_correction_is_kept_apart():
    doc = _load(
        pdf_with_text(
            [
                "Exercice 6\n" + LONG + "\nMontre que la vitesse est constante.",
                "Correction\n" + LONG + "\nLa distance vaut 180 km.\nDonc elle est constante.",
            ]
        )
    )
    reply = answer(
        [
            {
                "start": "Exercice 6 Une voiture",
                "end": "la vitesse est constante.",
                "correction": {"start": "Correction Une voiture roule", "end": "est constante."},
            }
        ]
    )
    reader, _, _ = scripted([reply])
    ex = (await reader.read(doc)).reading.exercises[0]
    assert "Montre que" in ex.statement and "180 km" not in ex.statement
    assert ex.correction.startswith("Correction") and "180 km" in ex.correction
    message = lesson_message(LessonRequest(lesson_statement(ex), correction=ex.correction))
    assert "<correction>" in message and "ne la montre pas" in message


def test_correction_is_not_sent_to_the_page(client, monkeypatch):  # noqa: F811
    import app.routes.entree as route

    reply = answer(
        [{"start": "Exercice 1", "correction": {"start": "Exercice 2", "end": "300 km."}}]
    )
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: scripted([reply])[0], raising=False)
    body = _upload(client, pdf_with_text(TWO_EXERCISES), "td.pdf").json()
    assert body["status"] == "lu"
    assert all("correction" not in ex for ex in body["exercises"])


# --- 3. « Une notion » from a course document ---------------------------------------------------


def test_notion_mode_uses_the_whole_document(client):  # noqa: F811
    lecture = _upload(client, pdf_with_text(TWO_EXERCISES), "cours.pdf").json()
    assert len(lecture["exercises"]) == 2
    events = _start(client, lecture=lecture["id"], mode="notion")
    assert events[1]["type"] == "lecture"  # no choice: not cut into exercises
    from app.routes.generation import _FIL

    session = _FIL[events[0]["id"]][0]
    assert "300 km" in session.request.source and "2 heures" in session.request.source
    assert session.request.statement.startswith("Explique la notion du document")
    message = lesson_message(session.request)
    assert "<source>" in message and "sans le lire mot à mot" in message
