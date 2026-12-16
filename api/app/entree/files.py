"""S09: an uploaded photo or PDF of an exercise -> pages ready to be read by the model.

- The type is told by the first bytes (never by the name): JPEG, PNG, WebP, HEIC/HEIF
  (iPhone photos, converted with pillow-heif), PDF. Anything else: `InputError` (415).
- Limits: ENTREE_TAILLE_MAX_MO (size). S13k, a whole TD: the text of every page of a PDF is
  read (cheap); ENTREE_PAGES_MAX is the number of pages sent as an image (scans first, then
  figures, then badly extracted formulas; the others go as text, said in `Document.note`);
  beyond ENTREE_PAGES_DEMANDE pages the student is asked for pages (`pages="1-3,5"`).
- Photos: EXIF orientation applied, long edge at most PHOTO_LONG_EDGE, sent as JPEG.
- PDF pages (pypdfium2): the text is extracted by the code. A page with enough text and no
  figure goes as text only (no image tokens); a page with a figure or formulas that were badly
  extracted goes as text + image; a scan (little or no text) as an image only, rendered
  SCAN_WIDTH pixels wide (enough to read an index).
- A small thumbnail (first page) is kept for the student to look at during the lesson.
Nothing here is logged: neither the bytes nor the text.
"""

import io
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from PIL import Image, ImageOps

from app.providers.llm import ImagePart

PHOTO_LONG_EDGE = 2000  # pixels: a photo is read at most this size (long edge)
SCAN_WIDTH = 1500  # pixels: a PDF page rendered as an image
THUMB_EDGE = 900
JPEG_QUALITY = 85
# SEC1: a decompression bomb (a tiny PNG of 20 000 x 20 000 pixels) or a PDF page drawn huge
# would fill the API's memory (768 MB): an image is refused beyond this many pixels before it is
# decoded, and a PDF page is never rendered beyond it
MAX_PIXELS = 40_000_000
PAGES_ASK = 40  # S13k: a longer PDF: the student says which pages (ENTREE_PAGES_DEMANDE)
IMAGE_RANK = {"scan": 0, "figure": 1, "formules": 2}  # S13k: which pages keep their image
MIN_TEXT_CHARS = 200  # less extracted text on a page: it is read from its image (a scan)
FIGURE_MIN_PATHS = 40  # vector paths on a page beyond which it holds a drawing
# S10c: a page goes as an image for a real figure only, never for an icon or a logo: an
# image covering FIGURE_MIN_AREA of the page or FIGURE_MIN_SIDE pixels on its long side
# (at the rendering scale: a formula drawn as a wide image counts, a « Vidéo » pictogram
# does not), an image repeated at the same place on several pages aside (a logo, a header);
# or FIGURE_MIN_PATHS drawn paths (thin lines aside: rules, underlines) whose box covers
# FIGURE_MIN_AREA of the page
FIGURE_MIN_AREA = 0.08
FIGURE_MIN_SIDE = 200
THIN_PT = 2.0  # a path thinner than this (in points) is a line, not a drawing
BAD_CHARS = (
    "[" + chr(0xFFFD) + chr(0xE000) + "-" + chr(0xF8FF) + "]"
)  # replacement / private-use (lost glyphs)

FORMATS = (
    "Format non pris en charge : envoie une photo (JPG, PNG, WebP, HEIC), un PDF, un document "
    "Word (.docx), des diapositives (.pptx) ou un texte (.txt, .md)."
)
KINDS = {"jpeg": "image", "png": "image", "webp": "image", "heic": "image", "pdf": "pdf"}


class InputError(ValueError):
    """A file that cannot be read: `status` is the HTTP status, the message is for the
    student (French)."""

    def __init__(self, status: int, message: str, code: str) -> None:
        super().__init__(message)
        self.status = status
        self.code = code


@dataclass
class Page:
    number: int  # 1-based, in the original document
    text: str = ""  # extracted by the code (PDF with text)
    image: ImagePart | None = None
    width: int = 0
    height: int = 0
    reason: str = ""  # why the image is sent: "photo", "scan", "figure", "formules", "image"
    label: str = ""  # S10: what the page is (« diapositive 3 », « image intégrée »)


@dataclass
class Document:
    kind: str  # "image", "pdf"; S10: "docx", "pptx", "texte", "web", "video"
    pages: list[Page] = field(default_factory=list)
    total_pages: int = 1
    thumbnail: bytes = b""  # JPEG
    name: str = ""  # S10: the file name, the title of a web page or a video
    url: str = ""  # S10: a web page or a video
    unsure_formulas: int = 0  # S10: Word equations kept as linear text
    text_only: list[int] = field(default_factory=list)  # S13k: pages whose image was not sent
    note: str = ""  # S13k: what the student is told about them (French)
    # D1: the PDF itself, kept until the pages of the exercise are drawn for the pin
    source: bytes = field(default=b"", repr=False)
    title: str = ""  # E2: the title written in the PDF's metadata ("" when none or generic)

    @property
    def images(self) -> int:
        return sum(1 for p in self.pages if p.image is not None)


def sniff(data: bytes) -> str:
    """The format of a file from its first bytes ("" when unknown)."""
    if data.startswith(b"%PDF-"):
        return "pdf"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpeg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    if data[4:8] == b"ftyp" and data[8:12] in (b"heic", b"heix", b"mif1", b"msf1", b"heif"):
        return "heic"
    return ""


def parse_pages(spec: str, total: int) -> list[int]:
    """ "1-3,5" -> [1, 2, 3, 5] (pages beyond `total` refused)."""
    out: list[int] = []
    for part in spec.replace(" ", "").split(","):
        if not part:
            continue
        m = re.fullmatch(r"(\d+)(?:-(\d+))?", part)
        if not m:
            raise InputError(422, "Pages à écrire comme « 1-3, 5 ».", "pages")
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        if a < 1 or b < a or b > total:
            raise InputError(
                422, f"Ce document a {total} pages : choisis entre 1 et {total}.", "pages"
            )
        out += [n for n in range(a, b + 1) if n not in out]
    return out


def _jpeg(img: Image.Image, quality: int = JPEG_QUALITY) -> bytes:
    buf = io.BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=quality, optimize=True)
    return buf.getvalue()


def _fit(img: Image.Image, edge: int) -> Image.Image:
    img = img.copy()
    img.thumbnail((edge, edge), Image.Resampling.LANCZOS)
    return img


def _image_page(img: Image.Image, number: int, reason: str, edge: int) -> Page:
    fitted = _fit(img, edge)
    return Page(
        number,
        image=ImagePart("image/jpeg", _jpeg(fitted)),
        width=fitted.width,
        height=fitted.height,
        reason=reason,
    )


def small_enough(img: Image.Image) -> bool:
    """SEC1: the size an image says in its header, before it is decoded."""
    width, height = img.size
    return 0 < width * height <= MAX_PIXELS


def scan_scale(width: float, height: float, wanted: float = SCAN_WIDTH) -> float:
    """SEC1: the scale of a PDF page rendered `wanted` pixels wide, lowered so that a page drawn
    very thin and very long (or with a huge UserUnit) never gives more than MAX_PIXELS."""
    width, height = max(1.0, width), max(1.0, height)
    scale = wanted / width
    if width * height * scale * scale > MAX_PIXELS:
        scale = (MAX_PIXELS / (width * height)) ** 0.5
    return scale


def _open_image(data: bytes, fmt: str) -> Image.Image:
    if fmt == "heic":
        from pillow_heif import register_heif_opener

        register_heif_opener()
    try:
        img = Image.open(io.BytesIO(data))
        if not small_enough(img):  # SEC1: checked before decoding (the header only)
            raise InputError(
                413, "Cette image est trop grande : réduis-la ou prends-la en photo.", "image"
            )
        img.load()
    except InputError:
        raise
    except Exception as exc:  # noqa: BLE001 - any decoder error: the file is unreadable
        raise InputError(422, "Cette image n'a pas pu être ouverte.", "image") from exc
    img = ImageOps.exif_transpose(img) or img
    if getattr(img, "n_frames", 1) > 1:
        img.seek(0)
    if img.mode not in ("RGB", "L"):
        background = Image.new("RGB", img.size, "white")  # transparent PNG: on white paper
        background.paste(img.convert("RGBA"), mask=img.convert("RGBA").split()[-1])
        img = background
    return img


def bad_formulas(text: str) -> bool:
    """Formulas that were badly extracted: lost glyphs, or many lines of 1-2 characters
    (a fraction or a matrix scattered by the extraction)."""
    if re.search(BAD_CHARS, text):
        return True
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    short = sum(1 for line in lines if len(line) <= 2)
    return len(lines) >= 8 and short / len(lines) > 0.3


Box = tuple[float, float, float, float]


def figure_in(width: float, height: float, images: list[Box], paths: list[Box]) -> bool:
    """S10c: whether a page holds a figure worth its image (see FIGURE_MIN_AREA): boxes are
    (left, bottom, right, top) in points, on a page of `width` x `height` points."""
    page_area = max(1.0, width * height)
    scale = SCAN_WIDTH / max(1.0, width)
    for left, bottom, right, top in images:
        w, h = right - left, top - bottom
        if w * h / page_area >= FIGURE_MIN_AREA or max(w, h) * scale >= FIGURE_MIN_SIDE:
            return True
    drawn = [b for b in paths if b[2] - b[0] >= THIN_PT and b[3] - b[1] >= THIN_PT]
    if len(drawn) < FIGURE_MIN_PATHS:
        return False
    left, bottom = min(b[0] for b in drawn), min(b[1] for b in drawn)
    right, top = max(b[2] for b in drawn), max(b[3] for b in drawn)
    return (right - left) * (top - bottom) / page_area >= FIGURE_MIN_AREA


def _boxes(page: Any, image_type: int, path_type: int) -> tuple[list[Box], list[Box]]:
    """The boxes of the images and of the paths of a page (in points)."""
    images: list[Box] = []
    paths: list[Box] = []
    for obj in page.get_objects(max_depth=1):
        if obj.type not in (image_type, path_type):
            continue
        try:
            left, bottom, right, top = (float(v) for v in obj.get_bounds())
        except Exception:  # noqa: BLE001 - a box pdfium cannot give: not counted
            continue
        (images if obj.type == image_type else paths).append((left, bottom, right, top))
    return images, paths


def _repeated(boxes: list[list[Box]]) -> set[Box]:
    """Image boxes found at the same place on several pages (a logo, a running header)."""
    seen: Counter[Box] = Counter()
    for page in boxes:
        seen.update({tuple(round(v) for v in b) for b in page})  # type: ignore[misc]
    return {b for b, n in seen.items() if n >= 2}


def kept_images(reasons: dict[int, str], max_images: int) -> set[int]:
    """S13k: the pages sent as an image, `max_images` at most: scans first (no text
    otherwise), then figures, then badly extracted formulas; in the order of the pages."""
    wanted = sorted((IMAGE_RANK.get(r, 3), n) for n, r in reasons.items() if r)
    return {n for _, n in wanted[: max(0, max_images)]}


def pages_note(dropped: list[int], total: int, max_images: int) -> str:
    if not dropped:
        return ""
    listed = ", ".join(map(str, dropped))
    return (
        f"J'ai lu le texte des {total} pages. Je n'ai regardé en image que {max_images} pages : "
        f"sur les pages {listed}, les figures et les formules peuvent être mal lues. "
        "Si ton exercice en dépend, envoie seulement ses pages."
    )


def _pdf_pages(data: bytes, chosen: str, max_pages: int, ask_pages: int = PAGES_ASK) -> Document:
    import pypdfium2 as pdfium
    import pypdfium2.raw as raw

    try:
        pdf = pdfium.PdfDocument(data)
    except pdfium.PdfiumError as exc:
        raise InputError(
            422, "Ce PDF n'a pas pu être ouvert (protégé par un mot de passe ?).", "pdf"
        ) from exc
    try:
        total = len(pdf)
        if total == 0:
            raise InputError(422, "Ce PDF est vide.", "pdf")
        numbers = parse_pages(chosen, total) if chosen.strip() else list(range(1, total + 1))
        if len(numbers) > max(ask_pages, max_pages):
            raise InputError(
                413,
                f"Ce PDF a {len(numbers)} pages : c'est trop pour le lire d'un coup "
                f"({max(ask_pages, max_pages)} pages au plus). Dis-moi quelles pages lire, "
                "par exemple celles de ton exercice (« 5-8 »).",
                "pages_max",
            )
        doc = Document("pdf", total_pages=total)
        img_type, path_type = raw.FPDF_PAGEOBJ_IMAGE, raw.FPDF_PAGEOBJ_PATH
        found = {n: _boxes(pdf[n - 1], img_type, path_type) for n in numbers}
        logos = _repeated([found[n][0] for n in numbers])
        texts: dict[int, str] = {}
        reasons: dict[int, str] = {}
        for n in numbers:
            page = pdf[n - 1]
            text = page.get_textpage().get_text_range().replace("\r\n", "\n").strip()
            images, paths = found[n]
            images = [b for b in images if tuple(round(v) for v in b) not in logos]
            figure = figure_in(page.get_width(), page.get_height(), images, paths)
            scan = len(text) < MIN_TEXT_CHARS
            texts[n] = text
            reasons[n] = (
                "scan" if scan else "figure" if figure else "formules" if bad_formulas(text) else ""
            )
        keep = kept_images(reasons, max_pages)  # S13k: every text, `max_pages` images at most
        for n in numbers:
            page, text = pdf[n - 1], texts[n]
            reason = reasons[n] if n in keep else ""
            if reasons[n] and not reason:
                doc.text_only.append(n)
            render = None
            if reason or not doc.thumbnail:
                scale = scan_scale(page.get_width(), page.get_height())
                render = page.render(scale=scale).to_pil()
            if not doc.thumbnail and render is not None:
                doc.thumbnail = _jpeg(_fit(render, THUMB_EDGE), 80)
            if reason:
                assert render is not None
                out = _image_page(render, n, reason, max(render.size))
                out.text = "" if reason == "scan" else text
            else:
                out = Page(n, text=text)
            doc.pages.append(out)
        doc.note = pages_note(doc.text_only, len(numbers), max_pages)
        doc.source = data
        doc.title = pdf_title(pdf)
        return doc
    finally:
        pdf.close()


# E2: a title the PDF's metadata often carries that names no course (the tool, the file)
_rx = re.compile  # patterns only (no Python evaluation anywhere)
_GENERIC_TITLE = _rx(
    r"(?i)(\.(?:pdf|docx?|pptx?|odt|odp|tex|key)\b|^microsoft\b|powerpoint|untitled|sans titre|"
    r"^diapositive\b|^slide\b|^presentation\d*$|^présentation\d*$|^document\d*$|^cm\d*$)"
)


def pdf_title(pdf) -> str:
    """E2 (feedback 62): the course's name written in the PDF's metadata, "" when it has none
    or only a file or tool name."""
    try:
        raw = str((pdf.get_metadata_dict() or {}).get("Title") or "")
    except Exception:  # noqa: BLE001 - a damaged metadata block: no title
        return ""
    title = re.sub(r"\s+", " ", raw).strip(" .-_")
    if not 4 <= len(title) <= 120 or _GENERIC_TITLE.search(title):
        return ""
    if not re.search(r"[A-Za-zÀ-ÿ]{3}", title):
        return ""
    return title


PAGE_EDGE = 1400  # D1: a page of the exercise shown in the pin (and opened in large)
PAGES_SHOWN = 12


def render_pages(doc: Document, numbers: list[int], edge: int = PAGE_EDGE) -> dict[int, bytes]:
    """D1: the pages `numbers` of a PDF drawn as JPEG (for the pin « Ton énoncé »): {} when
    the document is not a PDF or its bytes are gone. A page that cannot be drawn is skipped."""
    if doc.kind != "pdf" or not doc.source:
        return {}
    import pypdfium2 as pdfium

    out: dict[int, bytes] = {}
    try:
        pdf = pdfium.PdfDocument(doc.source)
    except pdfium.PdfiumError:
        return {}
    try:
        for n in numbers[:PAGES_SHOWN]:
            if not 1 <= n <= len(pdf) or n in out:
                continue
            try:
                page = pdf[n - 1]
                scale = edge / max(1.0, page.get_width(), page.get_height())
                out[n] = _jpeg(page.render(scale=scale * 1.0).to_pil().convert("RGB"), 80)
            except Exception:  # noqa: BLE001 - a page that cannot be drawn: the thumbnail stays
                continue
    finally:
        pdf.close()
    return out


def load(
    data: bytes,
    *,
    max_bytes: int,
    max_pages: int,
    pages: str = "",
    name: str = "",
    ask_pages: int = PAGES_ASK,
) -> Document:
    """The pages of an uploaded file, ready for the reading (see the module doc). S10: Word,
    slides and text files too (`app/entree/office.py`)."""
    from app.entree import office

    if not data:
        raise InputError(422, "Le fichier est vide.", "vide")
    if len(data) > max_bytes:
        mo = max_bytes // (1024 * 1024)
        raise InputError(
            413, f"Ce fichier dépasse {mo} Mo. Choisis les pages de ton exercice.", "taille"
        )
    fmt = sniff(data)
    if data.startswith(b"PK\x03\x04"):
        fmt = office.zip_kind(data)
        if fmt == "docx":
            return office.docx(data, name)
        if fmt == "pptx":
            return office.pptx(data, name, pages)
    elif not fmt:
        text = office.text_of(data)
        if text is not None:
            return office.plain(text, name=name)
    if not fmt:
        raise InputError(415, FORMATS, "format")
    if KINDS[fmt] == "pdf":
        return _pdf_pages(data, pages, max_pages, ask_pages)
    img = _open_image(data, fmt)
    page = _image_page(img, 1, "photo", PHOTO_LONG_EDGE)
    return Document("image", [page], 1, _jpeg(_fit(img, THUMB_EDGE), 80))
