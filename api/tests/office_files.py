"""S10: small Word and PowerPoint files built by the tests (minimal Office Open XML)."""

import io
import zipfile

from PIL import Image, ImageDraw

W_NS = (
    'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
    'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
    'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
)
P_NS = (
    'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
    'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
)
RELS = "http://schemas.openxmlformats.org/package/2006/relationships"
IMG_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"


def png(size=(600, 400), text="figure") -> bytes:
    img = Image.new("RGB", size, "white")
    ImageDraw.Draw(img).rectangle([20, 20, size[0] - 20, size[1] - 20], outline="black")
    ImageDraw.Draw(img).text((40, 40), text, fill="black")
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def _rels(items: list[tuple[str, str, str]]) -> str:
    body = "".join(
        f'<Relationship Id="{i}" Type="{t}" Target="{target}"/>' for i, t, target in items
    )
    return f'<?xml version="1.0"?><Relationships xmlns="{RELS}">{body}</Relationships>'


def para(text: str) -> str:
    return f'<w:p><w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'


def drawing(rid: str) -> str:
    return (
        "<w:p><w:r><w:drawing><wp:inline><a:graphic><a:graphicData><pic:pic><pic:blipFill>"
        f'<a:blip r:embed="{rid}"/></pic:blipFill></pic:pic></a:graphicData></a:graphic>'
        "</wp:inline></w:drawing></w:r></w:p>"
    )


FRACTION = (  # x = \frac{1}{2}
    "<w:p><w:r><w:t>Soit </w:t></w:r><m:oMath><m:r><m:t>x=</m:t></m:r><m:f><m:num><m:r>"
    "<m:t>1</m:t></m:r></m:num><m:den><m:r><m:t>2</m:t></m:r></m:den></m:f></m:oMath>"
    '<w:r><w:t xml:space="preserve"> et calcule.</w:t></w:r></w:p>'
)
POWER_SQRT = (  # \sqrt{x^{2}+α}
    '<w:p><m:oMathPara><m:oMath><m:rad><m:radPr><m:degHide m:val="1"/></m:radPr><m:deg/>'
    "<m:e><m:sSup><m:e><m:r><m:t>x</m:t></m:r></m:e><m:sup><m:r><m:t>2</m:t></m:r></m:sup>"
    "</m:sSup><m:r><m:t>+α</m:t></m:r></m:e></m:rad></m:oMath></m:oMathPara></w:p>"
)
UNKNOWN_MATH = "<w:p><m:oMath><m:phant><m:e><m:r><m:t>y</m:t></m:r></m:e></m:phant></m:oMath></w:p>"
TABLE = (
    "<w:tbl><w:tr><w:tc><w:p><w:r><w:t>t (s)</w:t></w:r></w:p></w:tc><w:tc><w:p><w:r>"
    "<w:t>v (m/s)</w:t></w:r></w:p></w:tc></w:tr><w:tr><w:tc><w:p><w:r><w:t>2</w:t></w:r>"
    "</w:p></w:tc><w:tc><w:p><w:r><w:t>14</w:t></w:r></w:p></w:tc></w:tr></w:tbl>"
)


def docx(body: str, images: dict[str, bytes] | None = None) -> bytes:
    images = images or {}
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types/>')
        z.writestr(
            "word/document.xml",
            f'<?xml version="1.0"?><w:document {W_NS}><w:body>{body}</w:body></w:document>',
        )
        rels = [(rid, IMG_REL, f"media/{rid}.png") for rid in images]
        z.writestr("word/_rels/document.xml.rels", _rels(rels))
        for rid, data in images.items():
            z.writestr(f"word/media/{rid}.png", data)
    return buf.getvalue()


def _sp(text: str, ph: str = "") -> str:
    nv = f'<p:nvPr><p:ph type="{ph}"/></p:nvPr>' if ph else "<p:nvPr/>"
    paras = "".join(f"<a:p><a:r><a:t>{line}</a:t></a:r></a:p>" for line in text.split("\n"))
    return f"<p:sp><p:nvSpPr>{nv}</p:nvSpPr><p:spPr/><p:txBody>{paras}</p:txBody></p:sp>"


def _pic(rid: str, cx: int, cy: int) -> str:
    return (
        f'<p:pic><p:blipFill><a:blip r:embed="{rid}"/></p:blipFill><p:spPr><a:xfrm>'
        f'<a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm></p:spPr></p:pic>'
    )


SLIDE_W, SLIDE_H = 12192000, 6858000


def pptx(slides: list[dict]) -> bytes:
    """slides: [{"text": "...", "notes": "...", "pics": [(bytes, share of the slide)]}]."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0"?><Types/>')
        ids = "".join(f'<p:sldId id="{256 + i}" r:id="rId{i + 1}"/>' for i in range(len(slides)))
        z.writestr(
            "ppt/presentation.xml",
            f'<?xml version="1.0"?><p:presentation {P_NS}><p:sldIdLst>{ids}</p:sldIdLst>'
            f'<p:sldSz cx="{SLIDE_W}" cy="{SLIDE_H}"/></p:presentation>',
        )
        z.writestr(
            "ppt/_rels/presentation.xml.rels",
            _rels(
                [(f"rId{i + 1}", "x/slide", f"slides/slide{i + 1}.xml") for i in range(len(slides))]
            ),
        )
        for i, s in enumerate(slides, 1):
            shapes = [_sp("3", "sldNum")]
            shapes += [_sp(s["text"])] if s.get("text") else []
            rels = []
            for j, (data, share) in enumerate(s.get("pics", [])):
                rid = f"rIdImg{j}"
                side = share**0.5
                shapes.append(_pic(rid, int(SLIDE_W * side), int(SLIDE_H * side)))
                rels.append((rid, IMG_REL, f"../media/s{i}i{j}.png"))
                z.writestr(f"ppt/media/s{i}i{j}.png", data)
            if s.get("notes"):
                rels.append(("rIdN", "x/notesSlide", f"../notesSlides/notesSlide{i}.xml"))
                z.writestr(
                    f"ppt/notesSlides/notesSlide{i}.xml",
                    f'<?xml version="1.0"?><p:notes {P_NS}><p:cSld><p:spTree>'
                    f"{_sp('', 'sldImg')}{_sp(s['notes'], 'body')}</p:spTree></p:cSld></p:notes>",
                )
            z.writestr(f"ppt/slides/_rels/slide{i}.xml.rels", _rels(rels))
            z.writestr(
                f"ppt/slides/slide{i}.xml",
                f'<?xml version="1.0"?><p:sld {P_NS}><p:cSld><p:spTree>{"".join(shapes)}'
                "</p:spTree></p:cSld></p:sld>",
            )
    return buf.getvalue()
