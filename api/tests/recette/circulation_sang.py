"""T1, case B: « La circulation du sang (5e) » of the trial of 15/12
(`docs/retours/essai-1512/RETOURS-CLAUDE.md`, points 9 to 12), a notion in « Je participe ».

What the scripted model does wrong, as the real one did:
- the first plan leaves steps 1 to 3 without a question (no stop);
- the figure of step 1 is a single red disc;
- the diagram of step 2 is one column with a box left empty and a red stroke linked to nothing.
"""

from __future__ import annotations

from app.generation.prompts import LessonRequest
from tests.recette.base import HEADER, START, Case, Played, walk

RED, BLUE, DARK = "#C0392B", "#2E86C1", "#34495E"

# the first plan: an « À retenir » in the middle, steps 1 to 3 never ask
PLAN_NO_STOP = (
    "Le sang et son rôle",
    "À retenir : le sang transporte",
    "Le trajet d'un globule rouge",
    "Le cœur, une double pompe",
    "Les vaisseaux",
    "À retenir",
)
PLAN_FIXED = (
    "Le sang et son rôle",
    "La double circulation",
    "Le trajet d'un globule rouge",
    "Le cœur, une double pompe",
    "À retenir",
)


def header(titles: tuple[str, ...]) -> dict:
    return {
        "version": 1,
        "lang": "fr",
        "layout": "cahier",
        "title": "La circulation du sang",
        "mode": "notion",
        "niveau": "college",
        "length": "moyen",
        "plan": [
            {"id": f"s{k}", "title": t, "kind": "explain", "dur": 35}
            for k, t in enumerate(titles, 1)
        ],
    }


def _text(el_id: str, text: str, **more) -> dict:
    return {"do": "draw", "el": {"type": "text", "id": el_id, "text": text, **more}}


def _label(el_id: str, text: str, near: str, side: str = "below", fig: str | None = None) -> dict:
    el = {
        "type": "text",
        "id": el_id,
        "text": text,
        "at": {"near": near, "side": side},
        "size": "s",
    }
    return el | ({"in": fig} if fig else {})


def s1(dirty: bool) -> dict:
    """`dirty`: the figure is a single red disc (point 10)."""
    cell = {"type": "circle", "id": "globule", "cx": 150, "cy": 150, "r": 34, "fill": RED}
    rest = [
        {"type": "line", "id": "paroi_h", "x1": 40, "y1": 90, "x2": 520, "y2": 90, "color": DARK},
        {"type": "line", "id": "paroi_b", "x1": 40, "y1": 210, "x2": 520, "y2": 210, "color": DARK},
        {"type": "circle", "id": "o2", "cx": 150, "cy": 150, "r": 9, "fill": BLUE},
        {"type": "arrow", "id": "sens", "x1": 220, "y1": 150, "x2": 400, "y2": 150, "color": RED},
        _label("l_sens", "sens du sang", "sens", "above"),
        _label("l_paroi", "vaisseau sanguin", "paroi_b"),
    ]
    items = [cell, _label("l_globule", "globule rouge : oxygène", "globule", "below")]
    return {
        "id": "s1",
        "kind": "explain",
        "beats": [
            {
                "say": "Ton corps a besoin d'oxygène partout, jusqu'au bout des doigts. C'est le "
                "sang qui le transporte, grâce à ses globules rouges.",
                "do": [
                    {"do": "section", "title": "Le sang et son rôle"},
                    _text("t_role", "Le **sang** transporte l'oxygène dans tout le corps."),
                    {
                        "do": "draw",
                        "el": {
                            "type": "figure",
                            "id": "vaisseau",
                            "w": 560,
                            "h": 300,
                            "items": items if dirty else [*items[:1], *rest[:2], items[1]],
                        },
                    },
                ],
            },
            {
                "say": "Chaque globule rouge porte de l'oxygène et avance dans un vaisseau "
                "sanguin, toujours dans le même sens."
                if not dirty
                else "Chaque globule rouge porte de l'oxygène et avance dans le sang, toujours "
                "dans le même sens.",
                "do": [
                    _text("t_globule", "Un **globule rouge** porte l'oxygène."),
                    *(
                        []
                        if dirty
                        else [{"do": "draw", "el": {**el, "in": "vaisseau"}} for el in rest[2:]]
                    ),
                ],
            },
            {
                "say": "Mais qui pousse le sang, et par où passe-t-il ? C'est ce que nous allons "
                "voir avec la double circulation.",
                "do": [_text("t_question", "Qui pousse le sang ? Par où passe-t-il ?")],
            },
        ],
    }


def _diagram(dirty: bool) -> list[dict]:
    if not dirty:  # two loops around the heart
        return [
            {
                "type": "flow",
                "id": "boucles",
                "x": 150,
                "y": 20,
                "boxes": [
                    {"id": "poumons", "text": "Poumons", "row": 0, "col": 0},
                    {"id": "coeur", "text": "Cœur", "row": 1, "col": 0},
                    {"id": "organes", "text": "Organes", "row": 2, "col": 0},
                ],
                "arrows": [
                    {"a": "coeur", "b": "poumons"},
                    {"a": "poumons", "b": "coeur"},
                    {"a": "coeur", "b": "organes"},
                    {"a": "organes", "b": "coeur"},
                ],
            }
        ]

    # one column, the box of the lungs left empty, a red stroke linked to nothing (point 9)
    def box(el_id: str, y: int) -> dict:
        return {"type": "rect", "id": el_id, "x": 190, "y": y, "w": 160, "h": 56, "color": DARK}

    def link(el_id: str, y: int) -> dict:
        return {
            "type": "arrow",
            "id": el_id,
            "x1": 270,
            "y1": y,
            "x2": 270,
            "y2": y + 54,
            "color": RED,
        }

    return [
        box("b_droit", 20),
        {
            "type": "text",
            "id": "l_droit",
            "text": "Cœur droit",
            "at": {"center": [270, 48]},
            "size": "s",
        },
        link("a1", 76),
        box("b_poumons", 130),
        link("a2", 186),
        box("b_organes", 240),
        {
            "type": "text",
            "id": "l_organes",
            "text": "Organes",
            "at": {"center": [270, 268]},
            "size": "s",
        },
        {"type": "line", "id": "trait", "x1": 440, "y1": 330, "x2": 500, "y2": 350, "color": RED},
    ]


def s2(dirty: bool) -> dict:
    return {
        "id": "s2",
        "kind": "question",
        "beats": [
            {
                "say": "Voici le schéma de la circulation. Au centre, le cœur : c'est la pompe "
                "qui pousse le sang dans tout le corps.",
                "do": [
                    {"do": "section", "title": "La double circulation"},
                    _text("t_double", "Le **cœur** pousse le sang dans deux boucles."),
                    {
                        "do": "draw",
                        "el": {
                            "type": "figure",
                            "id": "schema",
                            "w": 560,
                            "h": 380,
                            "items": _diagram(dirty),
                        },
                    },
                ],
            },
            {
                "say": "Première boucle : le cœur envoie le sang vers les poumons, où il se "
                "charge en oxygène.",
                "do": [
                    _text("t_boucle1", "Boucle 1 : cœur → **poumons** (le sang prend l'oxygène).")
                ],
            },
        ],
        "question": {
            "ask": "Après les poumons, le sang riche en oxygène va d'abord vers…",
            "genre": "predire",
            "choices": ["le cœur", "les organes", "les poumons encore"],
            "answer": {"type": "choice", "index": 0},
            "hints": ["Regarde le schéma : quelle flèche part des poumons ?"],
            "solution": [
                {
                    "say": "On pense souvent qu'il file droit aux organes. En fait il revient "
                    "au cœur, qui le relance : c'est la deuxième boucle.",
                    "do": [
                        _text("t_boucle2", "Boucle 2 : cœur → **organes**, puis retour au cœur."),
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
            "say": "Suivons un globule rouge. Il quitte le cœur, passe par les poumons, et y "
            "prend de l'oxygène : le sang devient rouge vif.",
            "do": [
                {"do": "section", "title": "Le trajet d'un globule rouge"},
                _text("t_trajet", "Dans les **poumons**, le globule rouge prend l'oxygène."),
                {
                    "do": "draw",
                    "el": {
                        "type": "figure",
                        "id": "trajet",
                        "w": 560,
                        "h": 260,
                        "items": [
                            {
                                "type": "rect",
                                "id": "r_poumons",
                                "x": 30,
                                "y": 90,
                                "w": 150,
                                "h": 70,
                                "color": DARK,
                            },
                            {
                                "type": "text",
                                "id": "lr_poumons",
                                "text": "Poumons",
                                "at": {"center": [105, 125]},
                                "size": "s",
                            },
                            {
                                "type": "rect",
                                "id": "r_organes",
                                "x": 380,
                                "y": 90,
                                "w": 150,
                                "h": 70,
                                "color": DARK,
                            },
                            {
                                "type": "text",
                                "id": "lr_organes",
                                "text": "Organes",
                                "at": {"center": [455, 125]},
                                "size": "s",
                            },
                            {
                                "type": "arrow",
                                "id": "aller",
                                "x1": 180,
                                "y1": 125,
                                "x2": 380,
                                "y2": 125,
                                "color": RED,
                            },
                            {
                                "type": "text",
                                "id": "l_aller",
                                "text": "sang riche en oxygène",
                                "at": {"near": "aller", "side": "above"},
                                "size": "s",
                            },
                        ],
                    },
                },
            ],
        },
        {
            "say": "Relancé par le cœur, il arrive dans un organe, un muscle par exemple, et "
            "lui donne son oxygène.",
            "do": [_text("t_organe", "Dans un **organe**, il donne son oxygène.")],
        },
    ],
    "question": {
        "ask": "Quand le sang repart d'un muscle, il est…",
        "genre": "qcm",
        "choices": ["pauvre en oxygène", "riche en oxygène", "sans globules rouges"],
        "answer": {"type": "choice", "index": 0},
        "hints": ["Le muscle vient de prendre quelque chose au sang."],
        "solution": [
            {
                "say": "Le muscle a pris l'oxygène : le sang repart pauvre en oxygène, plus "
                "sombre, et retourne au cœur.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "arrow",
                            "id": "retour",
                            "in": "trajet",
                            "x1": 380,
                            "y1": 150,
                            "x2": 180,
                            "y2": 150,
                            "color": BLUE,
                        },
                    },
                    {
                        "do": "draw",
                        "el": {
                            "type": "text",
                            "id": "l_retour",
                            "in": "trajet",
                            "text": "sang pauvre en oxygène",
                            "at": {"near": "retour", "side": "below"},
                            "size": "s",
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
            "say": "Le cœur est en réalité deux pompes collées : le côté droit et le côté "
            "gauche, qui battent en même temps.",
            "do": [
                {"do": "section", "title": "Le cœur, une double pompe"},
                _text("t_pompe", "Le cœur : **deux pompes** côte à côte."),
                {
                    "do": "draw",
                    "el": {
                        "type": "figure",
                        "id": "coeur",
                        "w": 560,
                        "h": 280,
                        "items": [
                            {
                                "type": "rect",
                                "id": "c_droit",
                                "x": 60,
                                "y": 90,
                                "w": 200,
                                "h": 110,
                                "color": BLUE,
                            },
                            {
                                "type": "text",
                                "id": "lc_droit",
                                "text": "Cœur droit",
                                "at": {"center": [160, 145]},
                                "size": "s",
                            },
                            {
                                "type": "rect",
                                "id": "c_gauche",
                                "x": 280,
                                "y": 90,
                                "w": 220,
                                "h": 110,
                                "color": RED,
                            },
                            {
                                "type": "text",
                                "id": "lc_gauche",
                                "text": "Cœur gauche",
                                "at": {"center": [390, 145]},
                                "size": "s",
                            },
                            {
                                "type": "arrow",
                                "id": "vers_poumons",
                                "x1": 160,
                                "y1": 90,
                                "x2": 160,
                                "y2": 30,
                                "color": BLUE,
                            },
                            {
                                "type": "text",
                                "id": "l_vers_poumons",
                                "text": "vers les poumons",
                                "at": {"near": "vers_poumons", "side": "left"},
                                "size": "s",
                            },
                        ],
                    },
                },
            ],
        },
        {
            "say": "Le côté droit reçoit le sang pauvre en oxygène et l'envoie aux poumons, "
            "tout près du cœur.",
            "do": [_text("t_droit", "Côté **droit** : vers les poumons.")],
        },
    ],
    "question": {
        "ask": "Le côté gauche du cœur envoie le sang vers…",
        "genre": "predire",
        "choices": ["les organes", "les poumons", "le côté droit"],
        "answer": {"type": "choice", "index": 0},
        "hints": ["Le sang qui revient des poumons est riche en oxygène : qui en a besoin ?"],
        "solution": [
            {
                "say": "Le côté gauche pousse le sang riche en oxygène vers tous les organes : "
                "c'est le plus musclé des deux.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "arrow",
                            "id": "vers_organes",
                            "in": "coeur",
                            "x1": 390,
                            "y1": 200,
                            "x2": 390,
                            "y2": 260,
                            "color": RED,
                        },
                    },
                    {
                        "do": "draw",
                        "el": {
                            "type": "text",
                            "id": "l_vers_organes",
                            "in": "coeur",
                            "text": "vers les organes",
                            "at": {"near": "vers_organes", "side": "right"},
                            "size": "s",
                        },
                    },
                    _text("t_gauche", "Côté **gauche** : vers les organes."),
                ],
            }
        ],
    },
}

S5 = {
    "id": "s5",
    "kind": "explain",
    "beats": [
        {
            "say": "À retenir : le sang fait deux boucles. Une petite, du cœur aux poumons, pour "
            "prendre l'oxygène.",
            "do": [
                {"do": "section", "title": "À retenir"},
                _text("t_ret1", "**À retenir** : petite boucle, cœur → poumons → cœur."),
            ],
        },
        {
            "say": "Et une grande boucle, du cœur aux organes, pour le distribuer. Le cœur est "
            "la pompe des deux.",
            "do": [_text("t_ret2", "Grande boucle : cœur → organes → cœur.")],
        },
    ],
}


def _final(played: Played) -> list[str]:
    out = []
    kinds = [p.kind for p in played.session.header.plan]
    if kinds != ["explain", "question", "question", "question", "explain"]:
        out.append(f"plan kinds {kinds}")
    first = [el for el in walk(played.steps[0]) if el.get("in") == "vaisseau"]
    if len([el for el in first if el.get("type") != "text"]) < 2:
        out.append("the figure of step 1 has a single drawing")
    boxes = {el.get("id") for el in walk(played.steps[1]) if el.get("in") == "schema"}
    if "trait" in boxes:
        out.append("the stroke linked to nothing is still in the diagram")
    return out


CASE = Case(
    name="circulation-sang",
    source="docs/retours/essai-1512/RETOURS-CLAUDE.md (points 9, 10, 11, 12)",
    request=LessonRequest("La circulation du sang (5e)", "notion"),
    fil_mode="interactif",
    replies={
        START: [{"header": header(PLAN_NO_STOP), "steps": [s1(dirty=True)]}],
        HEADER: [{"header": header(PLAN_FIXED)}],
        "s1": [{"step": s1(dirty=False)}],
        "s2": [{"step": s2(dirty=True)}, {"step": s2(dirty=False)}],
        "s3": [{"step": S3}],
        "s4": [{"step": S4}],
        "s5": [{"step": S5}],
    },
    cap=8,
    answers={"s2": "le cœur", "s3": "pauvre en oxygène", "s4": "les organes"},
    refused=("stops_missing", "figure_poor", "figure_empty_node", "figure_orphan"),
    final=_final,
)

# the same lesson with a plan that is right at once: step 1 is then kept as soon as it is read
# from the stream (`FilGenerator._early`), before the controls of the figures
CASE_STEP_1_EARLY = Case(
    name="circulation-sang-etape-1",
    source="docs/retours/essai-1512/RETOURS-CLAUDE.md (point 10)",
    request=LessonRequest("La circulation du sang (5e)", "notion"),
    fil_mode="interactif",
    replies={
        START: [{"header": header(PLAN_FIXED), "steps": [s1(dirty=True)]}],
        "s1": [{"step": s1(dirty=False)}],
        "s2": [{"step": s2(dirty=False)}],
        "s3": [{"step": S3}],
        "s4": [{"step": S4}],
        "s5": [{"step": S5}],
    },
    cap=6,
    answers=CASE.answers,
)
