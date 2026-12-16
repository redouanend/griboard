"""A1: the banners of the e-mails to the students, direction « Le tableau » (Redouane, 15/12).

Gmail and Outlook show neither the site's fonts nor an SVG: the whole banner is one PNG per
kind of e-mail (2x: 1120 px wide, shown at 560 px), served by the site from
`web/public/mails/<kind>.png` (`gabarit.banner_url`). It holds the small logo « Griboard »
in chalk, the title in chalk (Caveat 700, #f5f1e6) with a stroke of chalk below it, the
ledge of the board (10 px, #8a6a46) and Gribou over the bottom right corner, standing on the
ledge (no cream strip below it: in dark mode it would stay light). The titles are
generic: the first name is never in an image (it is the first line of the body).

`python -m app.scenario.cli mails --bandeaux` writes them again (Pillow, with
web/public/fonts/Caveat-Variable.ttf). Gribou comes from web/public/mails/gribou.png, made from
web/public/gribou.svg by `rsvg-convert` when it is there (else the PNG kept in the repo).
"""

import random
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

REPO = Path(__file__).resolve().parents[3]
PUBLIC = REPO / "web" / "public"
OUT_DIR = PUBLIC / "mails"
CAVEAT = PUBLIC / "fonts" / "Caveat-Variable.ttf"
GRIBOU_SVG = PUBLIC / "gribou.svg"
GRIBOU_PNG = OUT_DIR / "gribou.png"

SCALE = 2
WIDTH = 560  # css pixels (the e-mail's width)
BOARD_H = 140  # the black board
LEDGE_H = 10  # its ledge
# no cream strip under the ledge: a dark mode would leave it light; Gribou stands on the ledge
HEIGHT = BOARD_H + LEDGE_H
BOARD = "#23403a"
LEDGE = "#8a6a46"
PAPER = "#fbf8f1"
CHALK = (245, 241, 230)  # #f5f1e6
PAD = 28
GRIBOU_W = 92
GRIBOU_RIGHT = 18
GRIBOU_OVER = LEDGE_H - 1  # below the board: his feet on the ledge
TITLE_MAX_W = WIDTH - PAD - GRIBOU_W - GRIBOU_RIGHT - 16

# the kinds of e-mail and their generic title (also the `alt` of the image)
TITLES: dict[str, str] = {
    "lien-connexion": "Ton lien pour entrer",
    "bienvenue": "Bienvenue !",
    "paiement": "Paiement confirmé",
    "minutes": "Plus beaucoup de minutes",
    "resiliation": "Résiliation prise en compte",
    "fin-abonnement": "Ton abonnement est terminé",
    "compte-inactif": "On garde ton compte ?",
    # A2: the two reminders
    "minutes-revenues": "Tes minutes sont revenues",
    "reprendre": "On reprend ?",
}


def _font(size: float) -> ImageFont.FreeTypeFont:
    font = ImageFont.truetype(str(CAVEAT), round(size * SCALE))
    try:
        font.set_variation_by_axes([700])
    except (OSError, ValueError):  # a static font: kept as it is
        pass
    return font


def _gribou() -> Image.Image:
    if shutil.which("rsvg-convert") and GRIBOU_SVG.exists():
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        subprocess.run(
            ["rsvg-convert", "-w", str(GRIBOU_W * SCALE), str(GRIBOU_SVG), "-o", str(GRIBOU_PNG)],
            check=True,
        )
    return Image.open(GRIBOU_PNG).convert("RGBA")


def _chalk(layer: Image.Image, seed: int) -> Image.Image:
    """Chalk: the strokes a little soft, with small gaps where the chalk skipped."""
    rnd = random.Random(seed)
    alpha = layer.getchannel("A")
    holes = Image.new("L", layer.size, 255)
    draw = ImageDraw.Draw(holes)
    for _ in range(layer.size[0] * layer.size[1] // 90):
        x, y = rnd.randrange(layer.size[0]), rnd.randrange(layer.size[1])
        draw.point((x, y), fill=rnd.choice((40, 110, 170)))
    alpha = Image.composite(alpha, Image.new("L", layer.size, 0), holes)
    alpha = alpha.filter(ImageFilter.GaussianBlur(0.6))
    layer.putalpha(alpha)
    return layer


def _title_font(title: str) -> ImageFont.FreeTypeFont:
    size = 46.0
    while size > 30:
        font = _font(size)
        if font.getlength(title) <= TITLE_MAX_W * SCALE:
            return font
        size -= 2
    return _font(size)


def banner(title: str, seed: int = 7) -> Image.Image:
    s = SCALE
    image = Image.new("RGBA", (WIDTH * s, HEIGHT * s), PAPER)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, WIDTH * s, BOARD_H * s), fill=BOARD)
    draw.rectangle((0, BOARD_H * s, WIDTH * s, (BOARD_H + LEDGE_H) * s), fill=LEDGE)

    chalk = Image.new("RGBA", image.size, (0, 0, 0, 0))
    write = ImageDraw.Draw(chalk)
    logo = _font(20)
    write.text((PAD * s, 26 * s), "Griboard", font=logo, fill=(*CHALK, 180))
    font = _title_font(title)
    top = 58 * s
    write.text((PAD * s, top), title, font=font, fill=(*CHALK, 255))
    box = write.textbbox((PAD * s, top), title, font=font)
    # the stroke of chalk under the title (a little tilted, as in the mock-up)
    stroke = Image.new("RGBA", (150 * s, 4 * s), (*CHALK, 190))
    stroke = stroke.rotate(1.5, expand=True, resample=Image.Resampling.BICUBIC)
    chalk.alpha_composite(stroke, (PAD * s, min(box[3] + 8 * s, (BOARD_H - 14) * s)))
    image.alpha_composite(_chalk(chalk, seed))

    gribou = _gribou()
    gw, gh = gribou.size
    x = WIDTH * s - GRIBOU_RIGHT * s - gw
    y = (BOARD_H + GRIBOU_OVER) * s - gh
    image.alpha_composite(gribou, (x, y))
    return image.convert("RGB")


def write(out: Path = OUT_DIR) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, (kind, title) in enumerate(TITLES.items()):
        path = out / f"{kind}.png"
        banner(title, seed=7 + i).save(path, optimize=True)
        paths.append(path)
    return paths
