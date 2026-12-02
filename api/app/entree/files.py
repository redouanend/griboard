"""S09: an uploaded photo or PDF of an exercise -> pages ready to be read by the model.

- The type is told by the first bytes (never by the name): JPEG, PNG, WebP, HEIC/HEIF
  (iPhone photos, converted with pillow-heif), PDF. Anything else: `InputError` (415).
- Limits: ENTREE_TAILLE_MAX_MO (size) and ENTREE_PAGES_MAX (PDF pages; a longer PDF needs a
  choice of pages, `pages="1-3,5"`).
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
from dataclasses import dataclass, field

from PIL import Image, ImageOps

from app.providers.llm import ImagePart

PHOTO_LONG_EDGE = 2000  # pixels: a photo is read at most this size (long edge)
SCAN_WIDTH = 1500  # pixels: a PDF page rendered as an image
THUMB_EDGE = 900
JPEG_QUALITY = 85
MIN_TEXT_CHARS = 200  # less extracted text on a page: it is read from its image (a scan)
FIGURE_MIN_PATHS = 40  # vector paths on a page beyond which it holds a drawing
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


def _open_image(data: bytes, fmt: str) -> Image.Image:
    if fmt == "heic":
        from pillow_heif import register_heif_opener

        register_heif_opener()
    try:
        img = Image.open(io.BytesIO(data))
        img.load()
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


def _pdf_pages(data: bytes, chosen: str, max_pages: int) -> Document:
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
        if len(numbers) > max_pages:
            raise InputError(
                413,
                f"Ce PDF a {len(numbers)} pages ; Mon exercice en lit {max_pages} au plus. "
                "Choisis les pages de ton exercice.",
                "pages_max",
            )
        doc = Document("pdf", total_pages=total)
        for n in numbers:
            page = pdf[n - 1]
            text = page.get_textpage().get_text_range().replace("\r\n", "\n").strip()
            kinds = [obj.type for obj in page.get_objects(max_depth=1)]
            figure = raw.FPDF_PAGEOBJ_IMAGE in kinds or (
                kinds.count(raw.FPDF_PAGEOBJ_PATH) >= FIGURE_MIN_PATHS
            )
            scan = len(text) < MIN_TEXT_CHARS
            reason = (
                "scan" if scan else "figure" if figure else "formules" if bad_formulas(text) else ""
            )
            render = None
            if reason or not doc.thumbnail:
                scale = SCAN_WIDTH / max(1.0, page.get_width())
                render = page.render(scale=scale).to_pil()
            if not doc.thumbnail and render is not None:
                doc.thumbnail = _jpeg(_fit(render, THUMB_EDGE), 80)
            if reason:
                assert render is not None
                out = _image_page(render, n, reason, max(render.size))
                out.text = "" if scan else text
            else:
                out = Page(n, text=text)
            doc.pages.append(out)
        return doc
    finally:
        pdf.close()


def load(
    data: bytes, *, max_bytes: int, max_pages: int, pages: str = "", name: str = ""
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
        return _pdf_pages(data, pages, max_pages)
    img = _open_image(data, fmt)
    page = _image_page(img, 1, "photo", PHOTO_LONG_EDGE)
    return Document("image", [page], 1, _jpeg(_fit(img, THUMB_EDGE), 80))
