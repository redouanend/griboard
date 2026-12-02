"""S10c: the reading after the real measure of S10 (all calls simulated).

1. The partial fallback keeps the model's cut; dressing (« Diapositive N », short titles) does
   not lower the coverage; blocks listed out of order are put back; two exercises on a slide.
2. PDF pages as images for a real figure only; output limit after the document size; a retry
   that says the answer was cut short.
3. A notion is not an exercise: a document without exercise gives a lesson on its notion.
4. The web User-Agent, the 401 / 403 messages; the raw answer in `comparer`; audio bounded.
"""

import asyncio
import ctypes
import io
import json
import struct
import wave
from dataclasses import dataclass, field
from pathlib import Path

import httpx2 as httpx
import pypdfium2 as pdfium
import pypdfium2.raw as raw
import pytest
from PIL import Image

from app.entree.files import figure_in
from app.entree.reading import (
    COVERAGE_MIN,
    READ_MAX_TOKENS,
    Answer,
    Marks,
    Reading,
    cut,
    read_max_tokens,
    reading_prompt,
)
from app.providers.llm import LLMRequest, LLMResponse
from app.providers.registry import Usage, get_registry
from app.voice.tutors import NO_EXERCISE, start_texts
from tests.test_s09 import (  # noqa: F401 - `client` is a fixture
    _load,
    _start,
    _upload,
    client,
    pdf_with_text,
)
from tests.test_s09b import scripted
from tests.test_s09c import blocks_answer
from tests.test_s10 import COURSE, PUBLIC, _html, _resolver

ENTREES = Path(__file__).resolve().parents[2] / "docs" / "recette" / "entrees"
ROOT = Path(__file__).resolve().parents[2]


def _pptx():
    return _load((ENTREES / "economie-elasticite-prix.pptx").read_bytes(), name="eco.pptx")


def _docx():
    return _load((ENTREES / "physique-chute-libre-projectile.docx").read_bytes(), name="p.docx")


# the cut a careful model gives of the test slides (6 slides, 2 exercises on slide 5)
PPTX_BLOCKS = [
    {"kind": "autre", "start": "Microéconomie — L1", "end": "correction — TD 4"},
    {"kind": "cours", "title": "Élasticité-prix", "start": "Pourquoi mesurer", "end": "÷ (ΔP / P)"},
    {"kind": "cours", "start": "Lire la valeur de l’élasticité", "end": "sa valeur absolue."},
    {"kind": "cours", "start": "Exemple : le prix du pain", "end": "à court terme."},
    {
        "kind": "exercice",
        "title": "Le cinéma",
        "start": "Exercice 1 — Le cinéma",
        "end": "Comment évolue la recette ?",
    },
    {
        "kind": "exercice",
        "title": "Fonction de demande",
        "start": "Exercice 2 — Fonction de demande",
        "end": "l’élasticité vaut-elle −1 ?",
    },
    {
        "kind": "correction",
        "start": "Correction de l’exercice 1",
        "end": "baisse de 500 € (−12,5 %).",
        "exercise": 1,
    },
]


# --- 1. the cut, the dressing and the partial fallback -------------------------------------------


async def test_two_exercises_on_one_slide_and_the_correction_apart():
    reader, h, _ = scripted([blocks_answer(PPTX_BLOCKS)])
    result = await reader.read(_pptx())
    reading = result.reading
    assert len(h.requests) == 1 and not reading.fallback
    first, second = reading.exercises
    assert [first.title, second.title] == ["Le cinéma", "Fonction de demande"]
    assert "8 € à 10 €" in first.statement and "Q = 100 − 4P" in second.statement
    assert "Q = 100" not in first.statement and "3 500 €" in first.correction
    assert second.correction == "" and "3 500 €" not in first.statement + second.statement
    assert "prix du pain" in reading.course and "Le cinéma" not in reading.course
    assert reading.coverage >= 0.99  # « Diapositive N », « Exercices », « 1 »: dressing


async def test_a_correction_listed_before_the_next_exercise_is_put_back_in_order():
    blocks = PPTX_BLOCKS[:5] + [PPTX_BLOCKS[6], PPTX_BLOCKS[5]]
    reader, h, _ = scripted([blocks_answer(blocks)])
    reading = (await reader.read(_pptx())).reading
    assert len(h.requests) == 1 and reading.coverage >= COVERAGE_MIN
    first, second = reading.exercises
    assert "Q = 100 − 4P" in second.statement and "3 500 €" in first.correction


async def test_a_cut_that_forgets_15_percent_keeps_the_exercises():
    # the model ends exercise 2 at its first question and forgets slide 3, twice
    blocks = [dict(b) for b in PPTX_BLOCKS]
    blocks[5]["end"] = "Q = 100 − 4P."
    del blocks[2]
    reader, h, s = scripted([blocks_answer(blocks), blocks_answer(blocks)])
    result = await reader.read(_pptx())
    reading = result.reading
    assert result.retried and len(h.requests) == 2 and not s.requests
    assert result.records[-1].error_messages[0].endswith("du texte gardé")
    assert reading.fallback == "partiel" and len(reading.exercises) == 2
    first, second = reading.exercises
    # the rest of exercise 2 (same slide) joins it; slide 3 (alone) goes into the course
    assert "Pour quel prix" in second.statement and "Pour quel prix" not in reading.course
    assert "Exemples : loisirs" in reading.course and "loisirs" not in first.statement
    assert "Exercices" not in reading.course  # a piece of dressing only is left out
    assert reading.coverage >= 0.99  # nothing lost


async def test_a_long_text_before_the_first_block_goes_to_the_course():
    blocks = [{"kind": "exercice", "title": "X", "start": "Correction de l’exercice 1"}]
    reader, _, _ = scripted([blocks_answer(blocks), blocks_answer(blocks)])
    reading = (await reader.read(_pptx())).reading
    # slides 1 to 5 (more than CONTEXT_MAX) left out twice: the course, nothing lost
    assert reading.fallback == "partiel" and len(reading.exercises) == 1
    assert "Pourquoi mesurer" in reading.course and "Q = 100 − 4P" in reading.course
    assert reading.context == ""


def test_an_old_reading_with_a_boolean_fallback():
    total = Reading.model_validate({"exercises": [{"statement": "a"}], "fallback": True})
    assert total.fallback == "total"
    assert Reading.model_validate({"exercises": [], "fallback": False}).fallback == ""


async def test_the_word_test_document():
    blocks = [
        {"kind": "autre", "start": "Physique — Terminale", "end": "méthode et exercices"},
        {"kind": "cours", "title": "Chute libre", "start": "1. Cours 1.1 Le cadre",
         "end": "≈ 22,96 m."},
        {"kind": "exercice", "title": "Lancer franc", "start": "Exercice 1 — Le lancer franc",
         "end": "atteinte par le ballon."},
        {"kind": "exercice", "title": "Saut à ski", "start": "Exercice 2 — Le saut à ski",
         "end": "sa vitesse à l'atterrissage."},
        {"kind": "correction", "start": "4. Correction de l'exercice 1", "end": "≈ 3,78 m.",
         "exercise": 1},
    ]  # fmt: skip
    reader, _, _ = scripted([blocks_answer(blocks)])
    reading = (await reader.read(_docx())).reading
    assert [e.title for e in reading.exercises] == ["Lancer franc", "Saut à ski"]
    assert "3,78 m" in reading.exercises[0].correction and not reading.fallback
    assert reading.coverage >= 0.99


def test_dressing_does_not_lower_the_coverage():
    doc = _pptx()
    blocks = [Marks(**{k: v for k, v in b.items() if k != "exercise"}) for b in PPTX_BLOCKS]
    assert cut(doc, Answer(blocks=blocks)).coverage == 1.0


# --- 2. figures, output limit, a cut answer ------------------------------------------------------


def _pdf(images: list[tuple[float, float, float, float]], pages: int = 1) -> bytes:
    """A PDF of text pages with JPEG images at (x, y, width, height) in points on each."""
    pdf = pdfium.PdfDocument.new()
    text = "Exercice 1. Calculer la dérivée de la fonction f définie sur R par f(x) = x2. " * 6
    for _ in range(pages):
        page = pdf.new_page(612, 792)
        font = raw.FPDFText_LoadStandardFont(pdf.raw, b"Helvetica")
        for k in range(0, len(text), 80):
            obj = raw.FPDFPageObj_CreateTextObj(pdf.raw, font, 10.0)
            wide = (text[k : k + 80] + "\x00").encode("utf-16-le")
            raw.FPDFText_SetText(
                obj, ctypes.cast(ctypes.c_char_p(wide), ctypes.POINTER(raw.FPDF_WCHAR))
            )
            raw.FPDFPageObj_Transform(obj, 1, 0, 0, 1, 40, 700 - 14 * (k // 80))
            raw.FPDFPage_InsertObject(page.raw, obj)
        for x, y, w, h in images:
            buf = io.BytesIO()
            Image.new("RGB", (64, 64), "red").save(buf, "JPEG")
            buf.seek(0)
            img = pdfium.PdfImage.new(pdf)
            img.load_jpeg(buf, inline=True)
            img.set_matrix(pdfium.PdfMatrix(w, 0, 0, h, x, y))
            page.insert_obj(img)
        page.gen_content()
    out = io.BytesIO()
    pdf.save(out)
    return out.getvalue()


def test_a_small_icon_does_not_send_the_page_as_an_image():
    doc = _load(_pdf([(520, 740, 24, 24)]))  # a « Vidéo » pictogram
    assert doc.pages[0].image is None and doc.pages[0].reason == ""


def test_a_real_figure_sends_the_page_as_an_image():
    doc = _load(_pdf([(100, 150, 400, 300)]))  # a diagram, 25 % of the page
    assert doc.pages[0].image is not None and doc.pages[0].reason == "figure"


def test_a_logo_repeated_on_every_page_is_not_a_figure():
    doc = _load(_pdf([(40, 740, 160, 40)], pages=3))  # 400 px wide, same place on 3 pages
    assert all(p.reason == "" for p in doc.pages)
    assert _load(_pdf([(40, 740, 160, 40)])).pages[0].reason == "figure"  # alone: kept


def test_figure_rule_on_boxes():
    page = (612.0, 792.0)
    assert not figure_in(*page, [(0, 0, 30, 30)], [])
    assert figure_in(*page, [(0, 0, 90, 20)], [])  # a wide formula: 220 px long
    thin = [(0, i, 300, i + 0.5) for i in range(60)]  # rules and underlines
    assert not figure_in(*page, [], thin)
    drawn = [(i * 5, i * 5, i * 5 + 4, i * 5 + 4) for i in range(60)]  # a plotted curve
    assert figure_in(*page, [], drawn)


def test_the_output_limit_follows_the_document():
    assert read_max_tokens(_pptx()) == 2500 + 1200 * 6
    doc = _load(pdf_with_text(["x" * 100]))
    assert read_max_tokens(doc) == 3700
    long = _load(pdf_with_text(["mot " * 1000] * 10))
    assert read_max_tokens(long) == READ_MAX_TOKENS


@dataclass
class _CutShort:
    """A model whose first answer stops on the limit (`stop_reason` max_tokens)."""

    replies: list[str]
    requests: list[LLMRequest] = field(default_factory=list)

    async def complete(self, request: LLMRequest) -> LLMResponse:
        self.requests.append(request)
        n = len(self.requests)
        text = self.replies.pop(0)
        reason = "max_tokens" if n == 1 else "end_turn"
        return LLMResponse(text, "fake", Usage(), stop_reason=reason)


async def test_a_cut_answer_is_retried_with_a_shorter_answer_asked():
    from app.entree.reading import Reader

    good = blocks_answer(PPTX_BLOCKS)
    llm = _CutShort([good[: len(good) // 2], good])
    main = get_registry().get("haiku")
    reader = Reader(main, None, lambda spec: llm)
    result = await reader.read(_pptx())
    assert len(result.reading.exercises) == 2 and result.retried
    assert llm.requests[0].max_tokens <= read_max_tokens(_pptx())
    retry = llm.requests[1].messages[-1].content
    assert "coupée" in retry and "6 mots" in retry
    assert result.records[0].error_messages[0].startswith("réponse coupée")
    assert result.records[0].escalation_reason == "reprise:coupee"


# --- 3. a notion is not an exercise --------------------------------------------------------------


def test_the_prompts_say_what_an_exercise_is():
    prompt = reading_prompt()
    assert "demande quelque chose à l'élève" in prompt and "aucun `exercice`" in prompt
    video = (ROOT / "docs" / "PROMPT_VIDEO.md").read_text(encoding="utf-8")
    assert "jamais** « Exercice »" in video


def test_the_start_says_there_is_no_exercise():
    texts = start_texts("La dérivée", ["Le nombre dérivé"], no_exercise=True)
    assert texts[0].startswith(NO_EXERCISE) and "on voit la dérivée" in texts[0]
    assert NO_EXERCISE not in start_texts("La dérivée", ["a"])[0]


def test_my_exercise_on_a_course_explains_its_notion(client):  # noqa: F811
    course = "Cours : la vitesse moyenne\nLa vitesse moyenne est le quotient de la distance " * 4
    lecture = _upload(client, pdf_with_text([course]), "cours.pdf").json()
    assert lecture["status"] == "lu" and lecture["exercises"] == []
    events = _start(client, lecture=lecture["id"])
    types = [e["type"] for e in events]
    assert "choix" not in types and types[1] == "lecture"
    assert events[1]["notion"] and events[1]["sans_exercice"]
    header = next(e for e in events if e["type"] == "header")
    assert header["start"][0].startswith(NO_EXERCISE)
    state = client.get(f"/generation/fil/{events[0]['id']}").json()
    assert state["statement"].startswith("Explique la notion du document")
    assert state["start"][0].startswith(NO_EXERCISE)


def test_a_notion_lesson_on_a_course_does_not_say_it(client):  # noqa: F811
    course = "Cours : la vitesse moyenne\nLa vitesse moyenne est le quotient de la distance " * 4
    lecture = _upload(client, pdf_with_text([course]), "cours.pdf").json()
    events = _start(client, lecture=lecture["id"], mode="notion")
    assert events[1]["notion"] and not events[1]["sans_exercice"]


@pytest.fixture(autouse=True)
def _no_real_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "simule")


# --- 4. the web, the raw answers, the audio ------------------------------------------------------


def test_comparer_writes_the_raw_answer(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from app.scenario.cli import main as cli_main

    monkeypatch.setenv("DATABASE_URL", "")
    code = cli_main(
        [
            "comparer",
            "--fichier",
            str(ENTREES / "economie-elasticite-prix.pptx"),
            "--modeles",
            "haiku",
            "--simule",
            "--sortie",
            str(tmp_path),
        ]
    )
    assert code == 0
    out = json.loads(next(tmp_path.glob("*.json")).read_text(encoding="utf-8"))
    raw_answer = out["calls"][0]["raw"]
    assert raw_answer.startswith("{") and '"blocks"' in raw_answer
    assert out["reading"]["fallback"] in ("", "partiel", "total")


def _wiki_client() -> httpx.AsyncClient:
    """A server like Wikimedia: 403 without a way to contact in the User-Agent."""

    def handler(request: httpx.Request) -> httpx.Response:
        agent = request.headers.get("user-agent", "")
        if "@" not in agent and "http" not in agent:
            return httpx.Response(403, text="Please set a user-agent with contact info")
        return _html(COURSE)

    return httpx.AsyncClient(transport=httpx.MockTransport(handler), follow_redirects=False)


def test_a_site_that_wants_a_contact_reads_with_ours(monkeypatch: pytest.MonkeyPatch):
    from app.config import get_settings
    from app.entree import web

    resolver = _resolver({"fr.wikipedia.org": [PUBLIC]})
    url = "https://fr.wikipedia.org/wiki/Elasticite"
    page = asyncio.run(web.read_page(url, client=_wiki_client(), resolver=resolver))
    assert "nombre dérivé" in page.pages[0].text
    monkeypatch.setenv("WEB_USER_AGENT", "Griboard/1.0 lecture")  # no contact: refused
    get_settings.cache_clear()
    try:
        with pytest.raises(web.WebError) as err:
            asyncio.run(web.read_page(url, client=_wiki_client(), resolver=resolver))
    finally:
        get_settings.cache_clear()
    assert err.value.code == "refus"
    assert str(err.value).startswith("Ce site refuse la lecture automatique de cette page.")
    assert str(err.value).endswith("Colle le texte de la page ci-dessous.")
    assert "contact@" in (ROOT / ".env.example").read_text(encoding="utf-8")


def _mp3(path: Path, seconds: int) -> Path:
    """An MP3 (MPEG-1 layer III, 44.1 kHz, stereo) whose Xing header says `seconds`."""
    frames = seconds * 44100 // 1152
    frame = bytearray(b"\xff\xfb\x90\x64" + b"\0" * 32 + b"Xing" + struct.pack(">I", 1))
    frame += struct.pack(">I", frames) + b"\0" * 300
    path.write_bytes(b"ID3\x03\0\0\0\0\0\x0a" + b"\0" * 10 + bytes(frame) * 40)
    return path


def _wav(path: Path, seconds: int) -> Path:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(1)
        w.setframerate(8000)
        w.writeframes(b"\x80" * 8000 * seconds)
    return path


def test_the_duration_of_an_audio_file(tmp_path: Path):
    from app.entree import video

    assert video.audio_seconds(_mp3(tmp_path / "a.mp3", 7200), "audio/mpeg") == 7200
    assert video.audio_seconds(_wav(tmp_path / "a.wav", 90), "audio/wav") == 90
    assert video.audio_seconds(tmp_path / "a.wav", "audio/ogg") is None


def test_a_long_audio_file_is_cut_to_its_first_part(tmp_path: Path):
    from app.entree import video

    wav = _wav(tmp_path / "a.wav", 90)
    assert video.cut_audio(wav, "audio/wav", 60)
    with wave.open(str(wav), "rb") as w:  # still a valid WAV, 60 s long
        assert w.getnframes() == 8000 * 60
    mp3 = _mp3(tmp_path / "a.mp3", 7200)
    size = mp3.stat().st_size
    assert video.cut_audio(mp3, "audio/mpeg", 3600)
    assert abs(mp3.stat().st_size - (20 + (size - 20) // 2)) <= 1
    assert not video.cut_audio(tmp_path / "a.wav", "audio/ogg", 60)  # another format


def test_a_long_mp3_by_link_is_cut_here_not_by_offsets(tmp_path: Path):
    from app.entree import video
    from app.entree.video import Extract, Rules

    rules = Rules(max_s=3600)
    mp3 = _mp3(tmp_path / "b.mp3", 7200)
    extract = video.media_extract(video.audio_seconds(mp3, "audio/mpeg"), "", "", rules)
    assert extract == Extract(0, 3600) and not extract.whole(7200)
    assert Extract(0, 3600).whole(1800) and Extract(0, None).whole(None)
