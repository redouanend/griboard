"""T1, case A: the free fall of the trial of 15/12 (`docs/retours/essai-1512/RETOURS-CLAUDE.md`,
points 3, 5, 6, 7, 8), an exercise in « Je participe ».

What the scripted model does wrong, as the real one did:
- the first plan asks the result (« 1) Temps de chute ») before the method and the calculation;
- its titles carry the « 1) », « 2) » of the statement;
- the moving ball is drawn beside the still one (two balls);
- the time axis stops at 3 s while the fall lasts 3.03 s;
- the fall is animated in 2 s (too short to be seen).
"""

from __future__ import annotations

from app.generation.prompts import LessonRequest
from tests.recette.base import HEADER, START, TAKE_UP, Case, Played, walk

STATEMENT = (
    "Une balle est lâchée sans vitesse initiale d'une hauteur de 45 m (g = 9,8 m/s²). "
    "1) Combien de temps dure la chute ? 2) Quelle est sa vitesse à l'arrivée au sol ?"
)

# the plan of the trial, as the model wrote it: the result (s3) before the method (s4) and the
# calculation (s5); « 1) », « 2) » taken from the statement
PLAN_TRIAL = [
    ("s1", "La situation", "explain", 30),
    ("s2", "1) À ton avis, on fait quoi ?", "question", 35),
    ("s3", "1) Temps de chute", "question", 30),
    ("s4", "Méthode : quelle équation ?", "question", 30),
    ("s5", "Calcul du temps", "question", 30),
    ("s6", "2) Vitesse à l'arrivée", "question", 30),
    ("s7", "À retenir", "explain", 25),
]
ORDER_FIXED = ["s1", "s2", "s4", "s5", "s3", "s6", "s7"]  # same steps, same ids


def header(order: list[str] | None = None) -> dict:
    rows = {r[0]: r for r in PLAN_TRIAL}
    plan = [rows[i] for i in (order or [r[0] for r in PLAN_TRIAL])]
    return {
        "version": 1,
        "lang": "fr",
        "layout": "cahier",
        "title": "Chute libre d'une balle lâchée de 45 m",
        "mode": "exercise",
        "niveau": "lycee",
        "length": "long",
        "plan": [
            {"id": i, "title": t, "kind": k, "dur": d} | ({"genre": "methode"} if i == "s2" else {})
            for i, t, k, d in plan
        ],
        "consts": [
            {"name": "H", "value": 45, "unit": "m"},
            {"name": "g", "value": 9.8, "unit": "m/s²"},
        ],
        "vars": [{"name": "t", "unit": "s", "init": 0, "min": 0, "max": 3.03}],
        "defs": [
            {"name": "y", "expr": "max(H - 0.5 * g * t^2, 0)", "unit": "m"},
            {"name": "v", "expr": "g * t", "unit": "m/s"},
        ],
    }


TOWER = {"type": "rect", "id": "tour", "x": 60, "y": 60, "w": 80, "h": 320, "color": "#34495E"}
GROUND = {
    "type": "line",
    "id": "sol",
    "x1": 40,
    "y1": 380,
    "x2": 380,
    "y2": 380,
    "color": "#34495E",
}
BALL = {"type": "circle", "id": "ball", "cx": 220, "cy": 60, "r": 14, "fill": "#C0392B"}

S1 = {
    "id": "s1",
    "kind": "explain",
    "beats": [
        {
            "say": "Une balle est lâchée, sans vitesse, du haut d'une tour de quarante-cinq "
            "mètres. "
            "Voici la scène : la tour, le sol, et la balle tout en haut.",
            "do": [
                {"do": "section", "title": "La situation"},
                {
                    "do": "draw",
                    "el": {
                        "type": "text",
                        "id": "t_enonce",
                        "text": "Une balle est **lâchée** sans vitesse d'une hauteur de 45 m.",
                    },
                },
                {
                    "do": "draw",
                    "el": {
                        "type": "figure",
                        "id": "scene",
                        "w": 560,
                        "h": 420,
                        "items": [TOWER, GROUND, BALL],
                    },
                },
            ],
        },
        {
            "say": "Je note les données : la hauteur, quarante-cinq mètres, et la pesanteur, "
            "neuf virgule huit mètres par seconde carrée.",
            "do": [
                {
                    "do": "draw",
                    "el": {
                        "type": "dimension",
                        "id": "dim_h",
                        "in": "scene",
                        "x1": 420,
                        "y1": 60,
                        "x2": 420,
                        "y2": 380,
                        "color": "#7F8C8D",
                    },
                },
                {
                    "do": "draw",
                    "el": {
                        "type": "text",
                        "id": "lbl_h",
                        "in": "scene",
                        "text": "45 m",
                        "at": {"near": "dim_h", "side": "right"},
                        "size": "s",
                    },
                },
                {
                    "do": "draw",
                    "el": {
                        "type": "text",
                        "id": "t_data",
                        "text": "**Données** : $H = 45$ m, $g = 9{,}8$ m/s².",
                    },
                },
            ],
        },
        {
            "say": "On cherche deux choses : la durée de la chute, puis la vitesse de la balle "
            "quand elle touche le sol.",
            "do": [
                {
                    "do": "draw",
                    "el": {
                        "type": "text",
                        "id": "t_goal",
                        "text": "**Cherché** : la durée de chute $t_f$, la vitesse au sol $v_f$.",
                    },
                },
            ],
        },
    ],
}


def s2(dirty: bool) -> dict:
    """The method question; the fall is shown first. `dirty`: as the model wrote it on 15/12
    (two balls, an axis that stops at 3 s, a fall animated in 2 s)."""
    return {
        "id": "s2",
        "kind": "question",
        "beats": [
            {
                "say": "Avant tout calcul, regardons la balle tomber. À droite, sa hauteur se "
                "trace en fonction du temps, seconde après seconde.",
                "do": [
                    {"do": "section", "title": "1) À ton avis, on fait quoi ?"},
                    {
                        "do": "draw",
                        "el": {
                            "type": "text",
                            "id": "t_chute",
                            "text": "La hauteur $y$ de la balle en fonction du temps $t$.",
                        },
                    },
                    {
                        "do": "draw",
                        "el": {
                            "type": "figure",
                            "id": "graphe",
                            "w": 520,
                            "h": 380,
                            "items": [
                                {
                                    "type": "axes",
                                    "id": "ax",
                                    "x": 70,
                                    "y": 40,
                                    "w": 400,
                                    "h": 280,
                                    "xr": [0, 3 if dirty else 3.1],
                                    "yr": [0, 50],
                                    "xlabel": "t (s)",
                                    "ylabel": "y (m)",
                                },
                                {
                                    "type": "curve",
                                    "id": "y_curve",
                                    "on": "ax",
                                    "fn": "max(45 - 4.9 * x^2, 0)",
                                    "domain": [0, "t"],
                                    "color": "#C0392B",
                                },
                            ],
                        },
                    },
                    *([] if dirty else [{"do": "erase", "ids": ["ball"]}]),
                    {
                        "do": "draw",
                        "el": {
                            "type": "circle",
                            "id": "ball_t",
                            "in": "scene",
                            "cx": 220,
                            "cy": "380 - y * 320 / 45",
                            "r": 14,
                            "fill": "#C0392B",
                        },
                    },
                ],
            },
            {
                "say": "Regarde : la balle part doucement, puis elle descend de plus en plus "
                "vite, et la courbe plonge vers le sol.",
                "do": [
                    {"do": "animate", "var": "t", "to": 3.03, "dur": 2 if dirty else 4},
                    {"do": "point", "id": "y_curve"},
                ],
            },
        ],
        "question": {
            "ask": "Pour trouver la durée de la chute, on fait quoi ?",
            "genre": "methode",
            "choices": [
                "On écrit que la hauteur est nulle au sol",
                "On divise la hauteur par g",
                "On multiplie la hauteur par g",
            ],
            "answer": {"type": "choice", "index": 0},
            "hints": ["Que vaut la hauteur de la balle à l'instant où elle touche le sol ?"],
            "solution": [
                {
                    "say": "Diviser quarante-cinq par g ne donne pas des secondes. La bonne idée : "
                    "au sol, la hauteur est nulle, et c'est cette condition qui donne la durée.",
                    "do": [
                        {
                            "do": "draw",
                            "el": {
                                "type": "text",
                                "id": "t_methode",
                                "text": "**Méthode** : au sol, la hauteur est nulle.",
                            },
                        },
                    ],
                }
            ],
        },
    }


S4 = {
    "id": "s4",
    "kind": "question",
    "beats": [
        {
            "say": "La seule force sur la balle est son poids. La deuxième loi de Newton donne "
            "alors une accélération constante, égale à g, vers le bas.",
            "do": [
                {"do": "section", "title": "Méthode : quelle équation ?"},
                {
                    "do": "draw",
                    "el": {
                        "type": "math",
                        "id": "f_newton",
                        "tex": "\\sum \\vec{F} = m\\,\\vec{a} \\;\\Rightarrow\\; a = g",
                    },
                },
            ],
        },
    ],
    "question": {
        "ask": "Quelle équation donne la hauteur de la balle au cours du temps ?",
        "genre": "qcm",
        "choices": ["y = H − ½ g t²", "y = H − g t", "y = ½ g t²"],
        "answer": {"type": "choice", "index": 0},
        "hints": ["À t = 0, la balle est à la hauteur H, et sa vitesse grandit avec le temps."],
        "solution": [
            {
                "say": "Avec une accélération constante et sans vitesse au départ, la hauteur "
                "vaut H moins un demi de g t carré.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "math",
                            "id": "f_y",
                            "tex": "y(t) = H - \\tfrac{1}{2}\\,g\\,t^2",
                        },
                    },
                ],
            }
        ],
    },
}

S5 = {
    "id": "s5",
    "kind": "question",
    "beats": [
        {
            "say": "Au sol, la hauteur est nulle. J'écris cette condition, puis j'isole t carré "
            "d'un côté de l'égalité.",
            "do": [
                {"do": "section", "title": "Calcul du temps"},
                {
                    "do": "draw",
                    "el": {
                        "type": "math",
                        "id": "f_zero",
                        "tex": "H - \\tfrac{1}{2}\\,g\\,t_f^2 = 0",
                    },
                },
                {
                    "do": "draw",
                    "el": {"type": "math", "id": "f_t2", "tex": "t_f^2 = \\frac{2H}{g}"},
                },
            ],
        },
    ],
    "question": {
        "ask": "Combien vaut $t_f^2$, en s² ?",
        "genre": "calcul",
        "answer": {"type": "number", "value": 9.18, "tol": 0.02, "unit": "s²", "expr": "2 * H / g"},
        "hints": ["Remplace H par 45 et g par 9,8 dans la dernière ligne."],
        "solution": [
            {
                "say": "Deux fois quarante-cinq, quatre-vingt-dix, divisé par neuf virgule huit : "
                "environ neuf virgule dix-huit secondes carrées.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "math",
                            "id": "f_t2v",
                            "tex": "t_f^2 = \\frac{2 \\times 45}{9{,}8} "
                            "\\approx 9{,}18 \\text{ s}^2",
                            "checks": [{"expr": "2 * H / g", "value": 9.18, "tol": 0.02}],
                        },
                    },
                ],
            }
        ],
    },
}

S3 = {
    "id": "s3",
    "kind": "question",
    "beats": [
        {
            "say": "Il reste à passer de t carré à la durée elle-même : on prend la racine "
            "carrée, et on garde la valeur positive.",
            "do": [
                {"do": "section", "title": "1) Temps de chute"},
                {
                    "do": "draw",
                    "el": {"type": "math", "id": "f_racine", "tex": "t_f = \\sqrt{\\frac{2H}{g}}"},
                },
            ],
        },
    ],
    "question": {
        "ask": "Combien de temps dure la chute ?",
        "genre": "calcul",
        "answer": {
            "type": "number",
            "value": 3.03,
            "tol": 0.02,
            "unit": "s",
            "expr": "sqrt(2 * H / g)",
        },
        "hints": ["Prends la racine carrée de 9,18."],
        "solution": [
            {
                "say": "La racine de neuf virgule dix-huit vaut environ trois virgule zéro trois : "
                "la chute dure un peu plus de trois secondes.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "math",
                            "id": "f_tf",
                            "tex": "t_f = \\sqrt{9{,}18} \\approx 3{,}03 \\text{ s}",
                            "color": "#008343",
                            "role": "result",
                            "checks": [{"expr": "sqrt(2 * H / g)", "value": 3.03, "tol": 0.02}],
                        },
                    },
                    {"do": "box", "id": "f_tf"},
                ],
            }
        ],
    },
}

S6 = {
    "id": "s6",
    "kind": "question",
    "beats": [
        {
            "say": "Passons à la vitesse. Avec une accélération constante g et un départ arrêté, "
            "la vitesse grandit comme g fois le temps.",
            "do": [
                {"do": "section", "title": "2) Vitesse à l'arrivée"},
                {"do": "draw", "el": {"type": "math", "id": "f_v", "tex": "v(t) = g\\,t"}},
            ],
        },
    ],
    "question": {
        "ask": "Quelle est la vitesse de la balle à l'arrivée au sol ?",
        "genre": "calcul",
        "answer": {
            "type": "number",
            "value": 29.7,
            "tol": 0.2,
            "unit": "m/s",
            "expr": "g * sqrt(2 * H / g)",
        },
        "hints": ["Remplace t par la durée de chute, 3,03 s."],
        "solution": [
            {
                "say": "Neuf virgule huit fois trois virgule zéro trois : environ vingt-neuf "
                "virgule sept mètres par seconde, soit plus de cent kilomètres par heure.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "math",
                            "id": "f_vf",
                            "tex": "v_f = 9{,}8 \\times 3{,}03 \\approx 29{,}7 \\text{ m/s}",
                            "color": "#008343",
                            "role": "result",
                            "checks": [{"expr": "g * sqrt(2 * H / g)", "value": 29.7, "tol": 0.2}],
                        },
                    },
                    {"do": "box", "id": "f_vf"},
                ],
            }
        ],
    },
}

S7 = {
    "id": "s7",
    "kind": "explain",
    "beats": [
        {
            "say": "À retenir : dans une chute libre sans vitesse au départ, on écrit que la "
            "hauteur est nulle au sol pour trouver la durée.",
            "do": [
                {"do": "section", "title": "À retenir"},
                {
                    "do": "draw",
                    "el": {
                        "type": "text",
                        "id": "t_retenir",
                        "text": "**À retenir** : hauteur nulle au sol, donc $t_f = \\sqrt{2H/g}$.",
                    },
                },
            ],
        },
        {
            "say": "Puis la vitesse au sol s'obtient avec g fois cette durée. Ici, trois virgule "
            "zéro trois secondes et vingt-neuf virgule sept mètres par seconde.",
            "do": [
                {
                    "do": "draw",
                    "el": {
                        "type": "text",
                        "id": "t_retenir2",
                        "text": "Puis $v_f = g\\,t_f$ : ici 3,03 s et 29,7 m/s.",
                    },
                },
            ],
        },
    ],
}

TAKE_UP_S2 = {
    "reprise": [
        {
            "say": "Tu as proposé de diviser la hauteur par g : beaucoup le font, mais des "
            "mètres divisés par g ne donnent pas des secondes."
        },
        {"say": "Gardons plutôt l'idée de la hauteur nulle au sol, et avançons avec elle."},
    ]
}


def _final(played: Played) -> list[str]:
    """What the code must have done to this lesson."""
    out = []
    ids = [p.id for p in played.session.header.plan]
    if ids != ORDER_FIXED:
        out.append(f"plan {ids}: the method and the calculation do not come before the result")
    step = next(s for s in played.steps if s["id"] == "s2")
    acts = [a for beat in step["beats"] for a in beat.get("do") or []]
    drawn = next((k for k, a in enumerate(acts) if (a.get("el") or {}).get("id") == "ball_t"), -1)
    if drawn < 1 or acts[drawn - 1] != {"do": "erase", "ids": ["ball"]}:
        out.append("the still ball is not erased just before the moving one is drawn")
    axes = [el for el in walk(step) if el.get("type") == "axes"]
    if not axes or axes[0]["xr"][1] < 3.03:
        out.append(f"the time axis stops at {axes[0]['xr'][1] if axes else '?'} s (fall: 3.03 s)")
    titles = [a["title"] for s in played.steps for a in walk(s) if a.get("do") == "section"]
    # R48: every section numbered as the programme; « À ton avis » is no line of it: its step
    # opens the section of the step it is asked in
    want = ["1. La situation", "2. Méthode : quelle équation ?", "4. Temps de chute"]
    out += [f"section « {t} »: the method question is a section" for t in titles if "avis" in t]
    out += [f"section « {t} » missing: {titles}" for t in want if t not in titles]
    return out


CASE = Case(
    name="chute-libre",
    source="docs/retours/essai-1512/RETOURS-CLAUDE.md (points 3, 5, 6, 7, 8)",
    request=LessonRequest(STATEMENT, "exercise"),
    fil_mode="interactif",
    replies={
        START: [{"header": header(), "steps": [S1]}],
        HEADER: [{"header": header(ORDER_FIXED)}],
        "s2": [{"step": s2(dirty=True)}],
        "s4": [{"step": S4}],
        "s5": [{"step": S5}],
        "s3": [{"step": S3}],
        "s6": [{"step": S6}],
        "s7": [{"step": S7}],
        TAKE_UP: [TAKE_UP_S2],
    },
    cap=9,
    wrong={"s2": "On divise la hauteur par g"},
    answers={
        "s2": "On écrit que la hauteur est nulle au sol",
        "s4": "y = H − ½ g t²",
        "s5": "quatre-vingt-dix sur neuf virgule huit",
        "s3": "racine de (2 fois 45 sur 9,8)",
        "s6": "29,7",
    },
    refused=("plan_order",),
    final=_final,
)
