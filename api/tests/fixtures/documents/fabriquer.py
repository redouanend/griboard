"""R24: the test documents, made by us (original content, nothing copied from any course).

They replace the school files that the repository no longer holds (the real ones stay with
Redouane in `docs/recette/entrees-locales/`, never committed). Same useful features: number of
pages (4 / 3 / 7 / 24 / 5 / 40), LaTeX written as text, several exercises, course slides after
a statement, pages holding a drawn figure (sent as an image by the reading), a photo of a
statement whose figure is missing.

Run again (same output, deterministic) from `api/`:
    uv run python tests/fixtures/documents/fabriquer.py
It writes the PDF / JPG files next to it and `../s09c-lectures.json` (the readings the tests
give to the simulated model: the pages and the markers of each block).
"""

from __future__ import annotations

import io
import json
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FIXTURES = HERE.parent

# --- a minimal PDF writer: Helvetica text, plus small filled squares for a figure -------------


def _escape(line: str) -> str:
    return line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _figure_ops(kind: str) -> list[str]:
    """A drawing made of many small filled squares (each one a path for pdfium), in the lower
    half of the page, large enough to count as a figure (see `app/entree/files.py`)."""
    ops = ["0 0 0 rg"]
    left, bottom, width, height = 110.0, 120.0, 380.0, 200.0
    # the two axes, drawn with dots too
    for k in range(0, 39):
        ops.append(f"{left + k * 10:.1f} {bottom:.1f} 3 3 re f")
    for k in range(0, 20):
        ops.append(f"{left:.1f} {bottom + k * 10:.1f} 3 3 re f")
    for k in range(0, 60):
        x = k / 59
        if kind == "sigmoide":
            y = 1 / (1 + math.exp(-12 * (x - 0.5)))
        elif kind == "parabole":
            y = (2 * x - 1) ** 2
        elif kind == "droite":
            y = 0.15 + 0.7 * x
        else:  # "chaine": boxes of a pipeline
            y = 0.5 + 0.35 * math.sin(6 * math.pi * x)
        ops.append(f"{left + x * width:.1f} {bottom + y * height:.1f} 4 4 re f")
    return ops


def pdf(pages: list[tuple[str, str | None]]) -> bytes:
    """One page per item: (text, figure kind or None). Lines are split on '\\n'."""
    objs: list[bytes] = []
    kids = []
    for i, (text, figure) in enumerate(pages):
        page_id, content_id = 4 + 2 * i, 5 + 2 * i
        kids.append(f"{page_id} 0 R")
        ops = [
            f"BT /F1 11 Tf 50 {790 - 15 * k} Td ({_escape(line)}) Tj ET"
            for k, line in enumerate(text.split("\n"))
        ]
        if figure:
            ops += _figure_ops(figure)
        stream = "\n".join(ops).encode("cp1252")
        objs.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
            f"/Resources << /Font << /F1 3 0 R >> >> /Contents {content_id} 0 R >>".encode()
        )
        objs.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    head = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(pages)} >>".encode(),
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
    ]
    out = io.BytesIO()
    out.write(b"%PDF-1.4\n")
    offsets = []
    for n, body in enumerate(head + objs, start=1):
        offsets.append(out.tell())
        out.write(b"%d 0 obj\n" % n + body + b"\nendobj\n")
    xref = out.tell()
    out.write(b"xref\n0 %d\n0000000000 65535 f \n" % (len(offsets) + 1))
    for off in offsets:
        out.write(b"%010d 00000 n \n" % off)
    out.write(
        b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(offsets) + 1, xref)
    )
    return out.getvalue()


# --- the TD extracts (s09c): a statement, then course slides -----------------------------------

COURSE_TITLE = "Rappel de cours : classifieur logistique"

EX_GRADIENT = (
    "Exercice 3\n"
    "On cherche les poids $w_0, w_1, \\dots, w_d$ d'un modèle linéaire qui minimisent\n"
    "le coût quadratique $J(w) = \\frac{1}{2} \\sum_{i=1}^{n} (w^T x_i - y_i)^2$ sur n exemples.\n"
    "On utilise la descente de gradient : $w_k \\leftarrow w_k - \\alpha \\, g_k$,\n"
    "où $\\alpha$ est le pas d'apprentissage et $g_k = \\frac{\\partial J}{\\partial w_k}$.\n"
    "1) Calcule $g_k$ pour un seul exemple $(x_i, y_i)$ et montre qu'il s'écrit\n"
    "$g_k = e_i \\, x_{i,k}$ avec $e_i = w^T x_i - y_i$ l'erreur sur cet exemple.\n"
    "2) Que devient la mise à jour quand l'erreur $e_i$ est nulle ? Interprète.\n"
    "3"
)
SLIDES_GRADIENT = [
    (
        f"{COURSE_TITLE}\n"
        "Un classifieur binaire doit renvoyer une probabilité entre 0 et 1.\n"
        "On part d'un score linéaire $s = w^T x + b$, qui peut prendre n'importe quelle\n"
        "valeur réelle, et on le fait passer dans une fonction qui écrase les valeurs.\n"
        "Illustration : un dé à deux faces, pile ou face, dont on estime la chance.\n"
        "4",
        None,
    ),
    (
        f"{COURSE_TITLE}\n"
        "La fonction logistique : $\\sigma(s) = \\frac{1}{1 + e^{-s}}$, toujours dans ]0, 1[.\n"
        "Elle vaut 1/2 en $s = 0$, tend vers 1 quand s grandit et vers 0 quand s diminue.\n"
        "Le modèle : $P(y = 1 \\mid x) = \\sigma(w^T x + b)$ et "
        "$P(y = 0 \\mid x) = 1 - \\sigma(w^T x + b)$.\n"
        "On classe dans la classe 1 quand la probabilité dépasse un seuil, souvent 1/2.\n"
        "5",
        None,
    ),
    (
        f"{COURSE_TITLE}\n"
        "La réciproque de $\\sigma$ est le logit : "
        "$s = \\log \\frac{p}{1 - p}$, le log des chances.\n"
        "Le score linéaire mesure donc les chances de la classe 1 sur une échelle log.\n"
        "La frontière de décision $w^T x + b = 0$ est un hyperplan de l'espace des x.\n"
        "Figure : la courbe de $\\sigma$ en fonction du score s, de -6 à 6.\n"
        "6",
        "sigmoide",
    ),
]

EX_LOGLOSS = (
    "Exercice 4\n"
    "On reprend le classifieur logistique et un jeu de n exemples "
    "$(x_i, y_i)$, $y_i \\in \\{0, 1\\}$.\n"
    "La vraisemblance des données s'écrit $L(w) = \\prod_{i=1}^{n} p_i^{y_i} (1 - p_i)^{1 - y_i}$\n"
    "avec $p_i = \\sigma(w^T x_i)$ la probabilité prédite pour l'exemple i.\n"
    "1) Écris la perte $C(w) = -\\log L(w)$ comme une somme sur les exemples.\n"
    "2) Pourquoi minimiser $C(w)$ revient-il à maximiser la vraisemblance ?\n"
    "3) Calcule la perte d'un exemple bien classé avec $p_i = 0.9$ et $y_i = 1$.\n"
    "7"
)
SLIDES_LOGLOSS = [
    (
        f"{COURSE_TITLE}\n"
        "Entraîner le modèle, c'est choisir w pour que les données observées soient\n"
        "les plus probables possible : c'est le principe du maximum de vraisemblance.\n"
        "Illustration : une pièce lancée dix fois, dont on cherche la probabilité de pile.\n"
        "8",
        None,
    ),
    (
        f"{COURSE_TITLE}\n"
        "Mise à jour par descente de gradient sur la perte logistique :\n"
        "$C(w) = -\\sum_{i} \\left[ y_i \\log p_i + (1 - y_i) \\log (1 - p_i) \\right]$\n"
        "Le gradient garde une forme simple : $\\nabla C(w) = \\sum_{i} (p_i - y_i) \\, x_i$.\n"
        "On l'obtient avec la dérivée $\\sigma'(s) = \\sigma(s)(1 - \\sigma(s))$.\n"
        "9",
        None,
    ),
]


def _blocks(pages: list[tuple[str, str | None]], spans: list[tuple[str, str, int, int]]) -> list:
    """The blocks of a reading: (kind, title, first page, last page) -> the start marker (first
    words of the first page), the end marker (last words of the last page)."""
    out = []
    for kind, title, first, last in spans:
        start = " ".join(pages[first - 1][0].split()[:8])
        end = " ".join(pages[last - 1][0].split()[-8:])
        out.append(
            {
                "kind": kind,
                "title": title,
                "start": start,
                "end": end,
                "data": [],
                "figures": (
                    ["Courbe en S de la fonction logistique, de 0 à 1, qui vaut 1/2 au centre."]
                    if any(pages[p - 1][1] for p in range(first, last + 1))
                    else []
                ),
                "correction": None,
            }
        )
    return out


def _reading(pages, spans, expected: int) -> dict:
    return {
        "expected": expected,
        "pages": [{"page": n, "text": text} for n, (text, _) in enumerate(pages, start=1)],
        "blocks": _blocks(pages, spans),
        "doubt": {"flag": False, "reason": ""},
    }


def td_extracts() -> dict:
    one = [(EX_GRADIENT, None), *SLIDES_GRADIENT]
    two = [(EX_LOGLOSS, None), *SLIDES_LOGLOSS]
    both = one + two
    title_g, title_l = "Descente de gradient, coût quadratique", "Perte logistique"
    readings = {
        "td-un-exercice-4-pages": _reading(
            one, [("exercice", title_g, 1, 1), ("cours", "Classifieur logistique", 2, 4)], 1
        ),
        "td-un-exercice-3-pages": _reading(
            two, [("exercice", title_l, 1, 1), ("cours", "Maximum de vraisemblance", 2, 3)], 1
        ),
        "td-deux-exercices-7-pages": _reading(
            both,
            [
                ("exercice", title_g, 1, 1),
                ("cours", "Classifieur logistique", 2, 2),
                ("cours", "Fonction logistique et logit", 3, 4),
                ("exercice", title_l, 5, 5),
                ("cours", "Maximum de vraisemblance", 6, 7),
            ],
            2,
        ),
    }
    files = {
        "td-un-exercice-4-pages": one,
        "td-un-exercice-3-pages": two,
        "td-deux-exercices-7-pages": both,
    }
    return {"readings": readings, "files": files}


# --- a whole TD (s13k): 24 pages, 14 with a figure (10 go as an image, 4 as text only) ---------

SUBJECTS = [
    ("une suite géométrique", "$u_{n+1} = q \\, u_n$ avec $u_0 = 3$ et $q = 1/2$", "parabole"),
    ("une fonction affine", "$f(x) = a x + b$ qui passe par A(1, 2) et B(3, 6)", "droite"),
    ("une parabole", "$g(x) = x^2 - 4x + 3$ sur l'intervalle [0, 4]", "parabole"),
    ("un classifieur", "$p = \\sigma(2x - 1)$ pour un score x entre -3 et 3", "sigmoide"),
    ("un coût quadratique", "$J(w) = (w - 2)^2 + 1$ et un pas $\\alpha = 0.25$", "parabole"),
    ("une droite de régression", "les points (0, 1), (1, 3), (2, 4), (3, 6)", "droite"),
    ("une suite arithmétique", "$v_{n+1} = v_n + r$ avec $v_0 = 5$ et $r = -2$", "droite"),
    ("une chaîne de traitement", "trois étapes : capteur, filtre, puis décision", "chaine"),
]


def td_whole() -> list[tuple[str, str | None]]:
    pages: list[tuple[str, str | None]] = []
    for n, (name, given, figure) in enumerate(SUBJECTS, start=1):
        pages.append(
            (
                f"Exercice {n} : {name}\n"
                f"On étudie {name} définie par {given}.\n"
                "1) Écris les trois premières valeurs et décris leur évolution en une phrase.\n"
                "2) Donne une expression générale et justifie-la par un raisonnement court.\n"
                "3) Vérifie ton expression sur une valeur que tu calcules à la main.\n"
                f"Page {3 * n - 2}",
                None,
            )
        )
        pages.append(
            (
                f"Exercice {n} (suite)\n"
                "4) Lis sur la figure ci-dessous la valeur au point marqué et compare-la\n"
                "avec ta formule : l'écart doit rester inférieur à une graduation.\n"
                "5) Explique ce que représente la pente ou la courbure visible sur le tracé.\n"
                f"Figure {n} : le tracé de {name}, axes gradués de 0 à 10.\n"
                f"Page {3 * n - 1}",
                figure,
            )
        )
        pages.append(
            (
                f"Exercice {n} (indications)\n"
                "Pour la question 2, commence par écrire les deux premiers termes l'un sous\n"
                "l'autre et cherche ce qui passe de l'un à l'autre. Pour la question 4, place\n"
                "une règle sur le tracé plutôt que d'estimer à l'oeil ; garde deux décimales.\n"
                f"Page {3 * n}",
                figure if n <= 6 else None,
            )
        )
    return pages


# --- a course note for « Une notion » (s09b): 5 pages, the 3rd holds a figure ----------------

NOTION = [
    (
        "Biais, variance et analyse des erreurs d'un modèle\n"
        "Quand un modèle d'apprentissage se trompe, il faut savoir pourquoi avant de\n"
        "chercher à le corriger. Deux causes reviennent sans cesse : le biais, quand le\n"
        "modèle est trop simple pour suivre les données, et la variance, quand il colle\n"
        "si bien aux exemples d'entraînement qu'il ne généralise plus à de nouveaux cas.\n"
        "Cette note montre comment les distinguer à partir de deux erreurs mesurées.",
        None,
    ),
    (
        "On mesure l'erreur sur les données d'entraînement et sur des données de validation.\n"
        "Erreur d'entraînement haute et erreur de validation proche : le biais domine.\n"
        "Erreur d'entraînement basse et erreur de validation haute : la variance domine.\n"
        "On résume souvent : biais $\\longleftrightarrow$ variance, un compromis à régler.\n"
        "Plus de données réduit la variance, mais ne corrige presque jamais un biais.",
        None,
    ),
    (
        "Figure 1 : chaîne de reconnaissance de chiffres manuscrits, en trois étapes.\n"
        "L'image passe d'abord par un recadrage, puis par une extraction de traits, et\n"
        "enfin par un classifieur qui donne le chiffre. Pour savoir quelle étape coûte le\n"
        "plus d'erreurs, on remplace chacune à tour de rôle par une version parfaite et\n"
        "on regarde de combien la précision finale monte, ce qui est pratique pour",
        "chaine",
    ),
    (
        "comparer des étapes très différentes avec une seule mesure. Si un recadrage\n"
        "parfait fait gagner dix points et un classifieur parfait un seul point, c'est\n"
        "le recadrage qu'il faut améliorer en premier, même s'il paraît moins savant.\n"
        "Ce raisonnement s'appelle l'analyse par ablation quand on retire des étapes,\n"
        "et l'analyse d'erreur quand on remplace une étape par la vérité terrain.",
        None,
    ),
    (
        "En pratique, on commence par un modèle simple, on mesure les deux erreurs, puis\n"
        "on décide : modèle plus riche si le biais domine, régularisation ou données en\n"
        "plus si la variance domine. On évite ainsi des semaines de travail sur une étape\n"
        "qui ne compte pas, et on garde son énergie pour ce qui compte vraiment.",
        None,
    ),
]

# --- a long course for « Mon examen »: 40 pages, 5 chapters -----------------------------------

CHAPTERS = [
    ("Arbres de décision", "une suite de questions sur les variables, posées une à une"),
    ("Mesures d'impureté", "l'indice de Gini $G = 1 - \\sum_k p_k^2$ et l'entropie"),
    ("Élagage", "couper les branches qui n'améliorent pas l'erreur de validation"),
    ("Bagging et forêts", "moyenne de nombreux arbres appris sur des tirages des données"),
    ("Boosting", "des arbres courts ajoutés un à un, chacun corrige les erreurs du précédent"),
]


def course_40() -> list[tuple[str, str | None]]:
    pages: list[tuple[str, str | None]] = [
        (
            "Cours : arbres de décision et méthodes d'ensemble\n"
            "Plan du cours\n"
            + "\n".join(f"Chapitre {n} : {title}" for n, (title, _) in enumerate(CHAPTERS, 1))
            + "\nCe support a été écrit pour les tests de Griboard ; il ne reprend aucun cours.",
            None,
        )
    ]
    n_page = 2
    for c, (title, idea) in enumerate(CHAPTERS, start=1):
        for k in range(1, 9 if c < 5 else 8):
            pages.append(
                (
                    f"Chapitre {c} : {title} ({k})\n"
                    f"Idée du chapitre : {idea}.\n"
                    f"Point {k} : on illustre l'idée sur un petit jeu de données de dix lignes,\n"
                    "puis on écrit la règle obtenue et on compte les erreurs qu'elle commet.\n"
                    "À retenir : une règle simple qui se trompe peu vaut mieux qu'une règle\n"
                    "compliquée qui se trompe un peu moins sur les exemples déjà vus.\n"
                    f"Page {n_page}",
                    "parabole" if k == 4 else None,
                )
            )
            n_page += 1
    return pages


# --- a photo of a statement whose figure is not on the photo (s13k2) --------------------------

PHOTO_STATEMENT = [
    "Contrôle - architecture des ordinateurs",
    "Exercice 1. On étudie la petite machine décrite ci-après.",
    "Le schéma de la Figure 1 donne son chemin de données.",
    "1) Écrire la suite des micro-opérations de l'instruction ADD.",
    "2) Combien de cycles d'horloge faut-il pour l'exécuter ?",
]


def photo() -> bytes:
    img = Image.new("RGB", (1200, 900), (236, 232, 222))
    draw = ImageDraw.Draw(img)
    draw.rectangle((60, 40, 1140, 860), fill=(250, 249, 245))
    font = ImageFont.load_default(size=34)
    for k, line in enumerate(PHOTO_STATEMENT):
        draw.text((100, 90 + 70 * k), line, fill=(30, 30, 30), font=font)
    img = img.rotate(2.5, resample=Image.BICUBIC, fillcolor=(200, 196, 188))
    buf = io.BytesIO()
    img.save(buf, "JPEG", quality=82)
    return buf.getvalue()


def main() -> None:
    extracts = td_extracts()
    for name, pages in extracts["files"].items():
        (HERE / f"{name}.pdf").write_bytes(pdf(pages))
    (HERE / "td-complet-24-pages.pdf").write_bytes(pdf(td_whole()))
    (HERE / "notion-5-pages.pdf").write_bytes(pdf(NOTION))
    (HERE / "cours-40-pages.pdf").write_bytes(pdf(course_40()))
    (HERE / "photo-sujet-sans-figure.jpg").write_bytes(photo())
    fixture = {
        "_doc": (
            "R24: the readings the simulated model gives for the TD extracts made by "
            "tests/fixtures/documents/fabriquer.py (original content): pages transcribed, "
            "markers = first / last words of each block, the kind of each block."
        ),
        **extracts["readings"],
    }
    (FIXTURES / "s09c-lectures.json").write_text(
        json.dumps(fixture, ensure_ascii=False, indent=1) + "\n", encoding="utf-8"
    )


if __name__ == "__main__":
    main()
