"""S10: Word (.docx), slides (.pptx) and plain text (.txt, .md) -> pages for the same reading.

The code extracts everything it can; the model only gets the embedded images that may carry a
figure or formulas (see `keep_image`):
- Word: paragraphs, tables (cells joined by « | »), Office equations (OMML) converted to LaTeX
  between `$…$` when simple (`omml.to_latex`); an equation that cannot be converted is kept as
  its linear text, marked « [formule] » (no rendering here: it would need LibreOffice).
- Slides: the text of each slide in reading order, its tables and its notes; no rendering of the
  slides. A slide with almost no text and a large picture: that picture goes to the model.
- Text: as it is (UTF-8, or Windows-1252 as a fallback).
Each part of the text and each image is one `Page` (numbered in order), labelled (« diapositive
3 », « image intégrée »). Limits: TEXT_MAX characters of text, SLIDES_MAX slides (a longer deck:
choose the slides), MAX_IMAGES images (the largest first).
The files are ZIP archives read in memory: members are bounded (ZIP_MEMBER_MAX, ZIP_TOTAL_MAX)
and an XML with a DOCTYPE is refused (no entity tricks).
"""

import hashlib
import io
import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass

from PIL import Image

from app.entree import omml
from app.entree.files import (
    JPEG_QUALITY,
    PHOTO_LONG_EDGE,
    Document,
    InputError,
    Page,
    _jpeg,
    parse_pages,
    small_enough,
)
from app.providers.llm import ImagePart

NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "v": "urn:schemas-microsoft-com:vml",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
    "mc": "http://schemas.openxmlformats.org/markup-compatibility/2006",
}
W, A, P, R, M = (f"{{{NS[k]}}}" for k in ("w", "a", "p", "r", "m"))

TEXT_MAX = 40000  # characters of text in a document (beyond: choose the pages / slides)
SLIDES_MAX = 30
MAX_IMAGES = 10
IMAGE_MIN_SIDE = 150  # pixels: a smaller image is an icon or a bullet
POOR_SLIDE_CHARS = 200  # a slide with less text: its large picture goes to the model
LARGE_PICTURE = 0.25  # part of the slide area
ZIP_MEMBER_MAX = 60 * 1024 * 1024  # bytes once uncompressed
ZIP_TOTAL_MAX = 200 * 1024 * 1024
ZIP_RATIO_MAX = 200  # uncompressed / compressed (a ZIP bomb is far beyond)


def _member(z: zipfile.ZipFile, name: str) -> bytes | None:
    try:
        info = z.getinfo(name)
    except KeyError:
        return None
    if info.file_size > ZIP_MEMBER_MAX or (
        info.compress_size and info.file_size / info.compress_size > ZIP_RATIO_MAX
    ):
        raise InputError(422, "Ce fichier est mal formé.", "zip")
    return z.read(info)


def _xml(z: zipfile.ZipFile, name: str) -> ET.Element | None:
    data = _member(z, name)
    if data is None:
        return None
    if b"<!DOCTYPE" in data[:2000].upper() or b"<!ENTITY" in data.upper():
        raise InputError(422, "Ce fichier est mal formé.", "xml")
    try:
        return ET.fromstring(data)
    except ET.ParseError as exc:
        raise InputError(422, "Ce fichier est mal formé.", "xml") from exc


def _rels(z: zipfile.ZipFile, part: str) -> dict[str, str]:
    """Relationship id -> member name of a part (« word/document.xml »)."""
    folder, base = posixpath.split(part)
    root = _xml(z, posixpath.join(folder, "_rels", base + ".rels"))
    out: dict[str, str] = {}
    if root is None:
        return out
    for rel in root:
        target = rel.get("Target", "")
        if rel.get("TargetMode") == "External" or not target:
            continue
        name = target.lstrip("/") if target.startswith("/") else posixpath.join(folder, target)
        out[rel.get("Id", "")] = posixpath.normpath(name)
    return out


def zip_kind(data: bytes) -> str:
    """ "docx", "pptx" or "" for a ZIP archive."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names = set(z.namelist())
    except zipfile.BadZipFile:
        return ""
    if "word/document.xml" in names:
        return "docx"
    if "ppt/presentation.xml" in names:
        return "pptx"
    return ""


def text_of(data: bytes) -> str | None:
    """The text of a plain text file, or None when it is not text (binary)."""
    if b"\x00" in data[:8000]:
        return None
    for codec in ("utf-8-sig", "cp1252"):
        try:
            text = data.decode(codec)
        except UnicodeDecodeError:
            continue
        controls = sum(1 for c in text[:8000] if ord(c) < 32 and c not in "\n\r\t\f")
        return None if controls > 5 else text.replace("\r\n", "\n").replace("\r", "\n")
    return None


HINTS = {
    "diapositives": "Choisis les diapositives de ton exercice.",
    "pages": "Garde seulement ton exercice dans le fichier, ou colle son texte.",
    "parties": "Colle seulement la partie utile.",
}


def too_long(chars: int, unit: str) -> InputError:
    return InputError(
        413,
        f"Ce document a {chars} caractères de texte ; j'en lis {TEXT_MAX} au plus. " + HINTS[unit],
        "texte_max",
    )


# --- images ---------------------------------------------------------------------------------------


@dataclass
class _Image:
    order: int  # position in the document
    data: bytes
    area: float = 0.0  # part of the slide (slides only)
    forced: bool = False  # the large picture of a slide with almost no text
    label: str = ""


def _open(data: bytes) -> Image.Image | None:
    try:
        img = Image.open(io.BytesIO(data))
        if not small_enough(img):  # SEC1: a decompression bomb is never decoded
            return None
        img.load()
    except Exception:  # noqa: BLE001 - EMF / WMF / broken: not sent
        return None
    if img.mode not in ("RGB", "L"):
        bg = Image.new("RGB", img.size, "white")
        rgba = img.convert("RGBA")
        bg.paste(rgba, mask=rgba.split()[-1])
        img = bg
    return img


def keep_image(img: Image.Image, seen: int) -> bool:
    """An embedded image worth sending: not an icon, not repeated (a logo, a background)."""
    return min(img.size) >= IMAGE_MIN_SIDE and seen <= 1


def _image_page(img: Image.Image, label: str) -> Page:
    img = img.copy()
    img.thumbnail((PHOTO_LONG_EDGE, PHOTO_LONG_EDGE), Image.Resampling.LANCZOS)
    return Page(
        0,
        image=ImagePart("image/jpeg", _jpeg(img, JPEG_QUALITY)),
        width=img.width,
        height=img.height,
        reason="image",
        label=label,
    )


def _choose(images: list[_Image]) -> dict[int, Page]:
    """The images sent, by their order in the document: forced ones first, then the largest."""
    counts = hashlib_counts(images)
    opened: list[tuple[_Image, Image.Image]] = []
    for im in images:
        img = _open(im.data)
        if img is None:
            continue
        seen = counts[hashlib.sha256(im.data).hexdigest()]
        if im.forced or keep_image(img, seen):
            opened.append((im, img))
    opened.sort(key=lambda t: (not t[0].forced, -(t[0].area or t[1].width * t[1].height)))
    return {im.order: _image_page(img, im.label) for im, img in opened[:MAX_IMAGES]}


def hashlib_counts(images: list[_Image]) -> dict[str, int]:
    out: dict[str, int] = {}
    for im in images:
        key = hashlib.sha256(im.data).hexdigest()
        out[key] = out.get(key, 0) + 1
    return out


def _assemble(kind: str, parts: list[tuple[str, str] | _Image], name: str) -> Document:
    """Pages in order: consecutive texts merged (same label), images where they stand."""
    chosen = _choose([p for p in parts if isinstance(p, _Image)])
    doc = Document(kind, name=name)
    text: list[str] = []
    label = ""

    def flush() -> None:
        body = "\n".join(text).strip()
        if body:
            doc.pages.append(Page(len(doc.pages) + 1, text=body, label=label))
        text.clear()

    for part in parts:
        if isinstance(part, _Image):
            page = chosen.get(part.order)
            if page is not None:
                flush()
                page.number = len(doc.pages) + 1
                doc.pages.append(page)
            continue
        part_label, body = part
        if part_label != label:
            flush()
            label = part_label
        text.append(body)
    flush()
    doc.total_pages = len(doc.pages)
    if not doc.pages:
        raise InputError(422, "Je n'ai trouvé aucun texte dans ce document.", "vide")
    return doc


# --- Word -----------------------------------------------------------------------------------------


def _blip_ids(el: ET.Element) -> list[str]:
    ids = [b.get(f"{R}embed", "") for b in el.iter(f"{A}blip")]
    ids += [v.get(f"{R}id", "") for v in el.iter(f"{{{NS['v']}}}imagedata")]
    return [i for i in ids if i]


class _Word:
    def __init__(self, z: zipfile.ZipFile) -> None:
        self.z = z
        self.rels = _rels(z, "word/document.xml")
        self.parts: list[tuple[str, str] | _Image] = []
        self.order = 0
        self.chars = 0
        self.unsure = 0  # equations not converted

    def image(self, rid: str) -> None:
        name = self.rels.get(rid)
        data = _member(self.z, name) if name else None
        if data:
            self.order += 1
            self.parts.append(_Image(self.order, data, label="image intégrée"))

    def math(self, el: ET.Element) -> str:
        latex, ok = omml.to_latex(el)
        if not ok:
            self.unsure += 1
            return f"[formule] {latex}"
        return f"${latex}$" if latex else ""

    def runs(self, el: ET.Element, out: list[str]) -> None:
        """The text of a paragraph in order (equations and images where they stand)."""
        for child in el:
            tag = child.tag
            if tag == f"{W}t":
                out.append(child.text or "")
            elif tag == f"{W}tab":
                out.append("\t")
            elif tag in (f"{W}br", f"{W}cr"):
                out.append("\n")
            elif tag in (f"{M}oMath", f"{M}oMathPara"):
                out.append(self.math(child))
            elif tag in (f"{W}del", f"{W}instrText", f"{W}delText"):
                continue
            elif tag in (f"{W}drawing", f"{W}pict", f"{W}object"):
                for rid in _blip_ids(child):
                    self.text_flush(out)
                    self.image(rid)
            elif tag == f"{{{NS['mc']}}}AlternateContent":
                choice = child.find("mc:Choice", NS)
                self.runs(choice if choice is not None else child, out)
            else:
                self.runs(child, out)

    def text_flush(self, out: list[str]) -> None:
        line = "".join(out).strip()
        out.clear()
        if line:
            self.add(line)

    def add(self, line: str) -> None:
        self.chars += len(line)
        if self.chars > TEXT_MAX:
            raise too_long(self.chars, "pages")
        self.parts.append(("", line))

    def block(self, el: ET.Element) -> None:
        if el.tag == f"{W}p":
            out: list[str] = []
            self.runs(el, out)
            self.text_flush(out)
        elif el.tag == f"{W}tbl":
            for row in el.iter(f"{W}tr"):
                cells = []
                for cell in row.findall("w:tc", NS):
                    out: list[str] = []
                    for p in cell.iter(f"{W}p"):
                        self.runs(p, out)
                        out.append(" ")
                    cells.append(" ".join("".join(out).split()))
                if any(cells):
                    self.add(" | ".join(cells))
        elif el.tag == f"{W}sdt":
            content = el.find("w:sdtContent", NS)
            for child in content if content is not None else []:
                self.block(child)


def docx(data: bytes, name: str = "") -> Document:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        root = _xml(z, "word/document.xml")
        body = root.find("w:body", NS) if root is not None else None
        if body is None:
            raise InputError(422, "Ce document Word n'a pas pu être lu.", "docx")
        word = _Word(z)
        for el in body:
            word.block(el)
        doc = _assemble("docx", word.parts, name)
    doc.unsure_formulas = word.unsure
    return doc


# --- slides ---------------------------------------------------------------------------------------


def _para_text(p: ET.Element) -> str:
    out: list[str] = []
    for el in p.iter():
        if el.tag == f"{A}t" and el.text:
            out.append(el.text)
        elif el.tag == f"{A}br":
            out.append("\n")
    return "".join(out)


def _shape_text(sp: ET.Element) -> str:
    lines = []
    for body in sp.iter(f"{P}txBody"):
        for p in body.findall("a:p", NS):
            maths = [omml.to_latex(m)[0] for m in p.iter(f"{M}oMath")]
            line = _para_text(p).strip()
            if maths:  # an equation (a14:m): its LaTeX instead of its fallback text
                line = " ".join(f"${m}$" for m in maths if m) or line
            if line:
                lines.append(line)
    return "\n".join(lines)


def _placeholder(sp: ET.Element) -> str:
    ph = sp.find(".//p:nvPr/p:ph", NS)
    return ph.get("type", "body") if ph is not None else ""


def _slide_items(tree: ET.Element, area: float) -> tuple[list[str], list[tuple[str, float]]]:
    """(texts, pictures as (relationship id, part of the slide)) of a shape tree, in order."""
    texts: list[str] = []
    pics: list[tuple[str, float]] = []
    for el in tree:
        tag = el.tag
        if tag == f"{P}sp":
            if _placeholder(el) in ("sldNum", "dt", "ftr"):
                continue
            text = _shape_text(el)
            if text:
                texts.append(text)
            sppr = el.find("p:spPr", NS)
            pics += [(rid, 0.0) for rid in (_blip_ids(sppr) if sppr is not None else [])]
        elif tag == f"{P}pic":
            ext = el.find(".//a:xfrm/a:ext", NS)
            part = 0.0
            if ext is not None and area:
                part = int(ext.get("cx", 0)) * int(ext.get("cy", 0)) / area
            pics += [(rid, part) for rid in _blip_ids(el)]
        elif tag == f"{P}graphicFrame":
            for row in el.iter(f"{A}tr"):
                cells = [
                    " ".join(_para_text(p) for p in tc.iter(f"{A}p")).strip()
                    for tc in row.findall("a:tc", NS)
                ]
                if any(cells):
                    texts.append(" | ".join(cells))
        elif tag == f"{P}grpSp":
            t, p = _slide_items(el, area)
            texts += t
            pics += p
        elif tag == f"{{{NS['mc']}}}AlternateContent":
            choice = el.find("mc:Choice", NS)
            t, p = _slide_items(choice if choice is not None else el, area)
            texts += t
            pics += p
    return texts, pics


def _notes(z: zipfile.ZipFile, part: str) -> str:
    for target in _rels(z, part).values():
        if "notesSlide" in target:
            root = _xml(z, target)
            tree = root.find(".//p:spTree", NS) if root is not None else None
            if tree is None:
                return ""
            texts = [
                _shape_text(sp)
                for sp in tree.findall("p:sp", NS)
                if _placeholder(sp) not in ("sldNum", "sldImg", "hdr", "dt", "ftr")
            ]
            return "\n".join(t for t in texts if t)
    return ""


def pptx(data: bytes, name: str = "", chosen: str = "") -> Document:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        pres = _xml(z, "ppt/presentation.xml")
        if pres is None:
            raise InputError(422, "Cette présentation n'a pas pu être lue.", "pptx")
        rels = _rels(z, "ppt/presentation.xml")
        slides = [
            rels[s.get(f"{R}id", "")] for s in pres.iter(f"{P}sldId") if s.get(f"{R}id", "") in rels
        ]
        if not slides:
            raise InputError(422, "Cette présentation n'a aucune diapositive.", "vide")
        numbers = parse_pages(chosen, len(slides)) if chosen.strip() else []
        numbers = numbers or list(range(1, len(slides) + 1))
        if len(numbers) > SLIDES_MAX:
            raise InputError(
                413,
                f"Cette présentation a {len(numbers)} diapositives ; j'en lis {SLIDES_MAX} au "
                "plus. Choisis les diapositives de ton exercice.",
                "pages_max",
            )
        size = pres.find("p:sldSz", NS)
        area = int(size.get("cx", 0)) * int(size.get("cy", 0)) if size is not None else 0
        parts: list[tuple[str, str] | _Image] = []
        chars = order = 0
        for n in numbers:
            part = slides[n - 1]
            root = _xml(z, part)
            tree = root.find(".//p:spTree", NS) if root is not None else None
            if tree is None:
                continue
            texts, pics = _slide_items(tree, area)
            notes = _notes(z, part)
            label = f"diapositive {n}"
            body = "\n".join(texts)
            if notes:
                body += f"\nNotes : {notes}"
            chars += len(body)
            if chars > TEXT_MAX:
                raise too_long(chars, "diapositives")
            parts.append((label, f"Diapositive {n}\n{body}".strip()))
            slide_rels = _rels(z, part)
            poor = len("".join(texts)) < POOR_SLIDE_CHARS
            for rid, share in pics:
                data_ = _member(z, slide_rels[rid]) if rid in slide_rels else None
                if data_:
                    order += 1
                    forced = poor and share >= LARGE_PICTURE
                    parts.append(_Image(order, data_, share, forced, f"image, diapositive {n}"))
        doc = _assemble("pptx", parts, name)
    doc.total_pages = len(slides)
    return doc


# --- text -------------------------------------------------------------------------------------


def plain(text: str, kind: str = "texte", name: str = "", label: str = "") -> Document:
    """A text as one page (a .txt / .md file, a pasted text, a web page, a video summary)."""
    text = re.sub(r"\n{3,}", "\n\n", text.replace("\r\n", "\n")).strip()
    if not text:
        raise InputError(422, "Ce texte est vide.", "vide")
    if len(text) > TEXT_MAX:
        raise too_long(len(text), "parties")
    return Document(kind, [Page(1, text=text, label=label)], 1, name=name)
