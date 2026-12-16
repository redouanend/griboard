# ruff: noqa: E501 - the cases are sentences, kept on one line each
"""O1: the bench of the student's interventions (coherence of the tutor's answers).

Realistic interventions during a lesson on the derivative (step 2 of 4 begun, three elements on
the board), each with the properties its answer must have. Two ways to play it:

- simulated (tests, no cost): each case gives the model's decisions in order; the first one is
  often wrong on purpose (beside the question, an announcement not carried, a wrong resume
  point, a verdict contradicted) and the code must refuse it, then keep the second;
- real (`uv run python -m app.generation.banc_interventions --reel`, run by Redouane): the
  exchange model of the configuration (ROLE_ECHANGES, through the adaptation module) decides;
  the same properties are checked on its answers; one line a case, then a summary and the cost.

A case of a chain (`suite`) is played after the one before it, whose exchange is added to the
recent exchanges the decision sees (2 or 3 interventions in a row). R16: the last answer of the
tutor and the clarifying question pending are kept as in a lesson (`referent.py`): the next
case sees the last exchange first.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.generation import coherence, referent, traces
from app.generation.judge import Decision, decide
from app.generation.presented import PresentationState, Turn, Visible

STATEMENT = "Explique la dérivée d'une fonction en un point, à partir du taux d'accroissement."
PLAN = ["Le taux d'accroissement", "La limite du taux", "La dérivée de x²", "À retenir"]
BOARD = [
    ("s1_t", "Taux d'accroissement : (f(a+h) − f(a)) / h", "formule"),
    ("s1_fig", "Courbe de f avec la sécante entre a et a+h", "figure"),
    ("s2_lim", "f'(a) = limite quand h tend vers 0 du taux", "formule"),
]
SAID = [
    "Le taux d'accroissement mesure la pente de la sécante entre a et a+h.",
    "Maintenant on fait tendre h vers 0 : la sécante devient la tangente.",
]
QUESTION = "Que vaut le taux d'accroissement de x² entre 1 et 3 ?"


def base_state(**over: Any) -> PresentationState:
    """Step 2 of 4 begun, the board and the last sentences said; `over` changes a field."""
    data: dict[str, Any] = {
        "etape": 2,
        "etapes": 4,
        "titre": PLAN[1],
        "dites": list(SAID),
        "tableau": [Visible(id=i, sens=s, type=t) for i, s, t in BOARD],
        "fini": "s2_lim",
        "restantes": PLAN[2:],
    }
    data |= over
    return PresentationState(**data)


@dataclass
class Expect:
    """The properties of the answer (None / empty: not checked)."""

    ok: bool = True
    forme: tuple[str, ...] = ()
    resume: tuple[str, ...] = ()
    mentions: tuple[str, ...] = ()  # one of these words at least in what is said (any case)
    never: tuple[str, ...] = ()  # none of these words in what is said
    back_to: int | None = None
    wipe: bool | None = None
    erase: tuple[str, ...] = ()
    size: str | None = None
    acts: tuple[str, ...] = ()  # names of actions of the register carried out
    silent: bool | None = None
    first_refused: str = ""  # simulated: the first decision refused for this cause (start)
    about: str | None = None  # R16: what the request is about (« reponse », « etape », « doute »)
    writes: tuple[str, ...] = ()  # R16: one of these words at least in what the mini-step writes
    once: bool = False  # R29: decided at the first call (never asked again: 1 to 2 s saved)
    repaired: str = ""  # R29 simulated: a repair of the code (start of its name) was made


@dataclass
class Case:
    name: str
    family: str
    heard: str
    expect: Expect
    replies: list[dict] = field(default_factory=list)  # simulated decisions, in order
    state: dict[str, Any] = field(default_factory=dict)
    suite: list[Case] = field(default_factory=list)  # played after this one (a chain)


def _d(dit: str = "", **more: Any) -> dict:
    out: dict[str, Any] = {
        "intentions": ["question_cours"],
        "reponse": "repondre",
        "reprise": "auto",
        "actions": [],
        "forme": "orale",
        "dit": dit,
        "pedagogie": "directe",
    }
    out.update(more)
    return out


ANSWER = {"question": QUESTION}
BESIDE = Expect(first_refused="réponse à côté")
ANNOUNCE = "annoncé"


def _beside(
    name: str, heard: str, bad: str, good: str, mentions: tuple[str, ...], **st: Any
) -> Case:
    return Case(
        name,
        "a_cote",
        heard,
        Expect(mentions=mentions, first_refused="réponse à côté"),
        [_d(bad, cible=heard), _d(good, cible=heard)],
        st,
    )


CASES: list[Case] = [
    # --- questions de cours ---------------------------------------------------------------------
    Case(
        "cours-limite",
        "question",
        "c'est quoi une limite exactement ?",
        Expect(forme=("orale",), resume=("auto",), mentions=("limite",)),
        [
            _d(
                "Une limite, c'est la valeur dont le taux s'approche quand h devient minuscule.",
                cible="Qu'est-ce qu'une limite ?",
            )
        ],
    ),
    Case(
        "cours-tangente",
        "question",
        "pourquoi la sécante devient la tangente ?",
        Expect(mentions=("sécante", "tangente")),
        [
            _d(
                "Quand h tend vers 0, les deux points de la sécante se rapprochent : elle finit par toucher la courbe en un seul point, c'est la tangente.",
                cible="Pourquoi la sécante devient-elle la tangente ?",
                montrer=["s1_fig"],
            )
        ],
    ),
    Case(
        "cours-h",
        "question",
        "h c'est quoi dans la formule ?",
        Expect(mentions=("h", "écart")),
        [
            _d(
                "h, c'est l'écart entre les deux abscisses a et a+h de la sécante.",
                cible="Que représente h ?",
                montrer=["s1_t"],
            )
        ],
    ),
    Case(
        "cours-pente",
        "question",
        "la dérivée c'est la pente de quoi ?",
        Expect(mentions=("pente", "tangente")),
        [
            _d(
                "C'est la pente de la tangente à la courbe au point a.",
                cible="La dérivée est la pente de quoi ?",
            )
        ],
    ),
    # --- je comprends pas -----------------------------------------------------------------------
    Case(
        "incompris-seul",
        "incompris",
        "je comprends pas",
        Expect(mentions=("sécante", "tangente", "h")),
        [
            _d(
                "Je le redis autrement : plus h est petit, plus la sécante colle à la courbe, et à la fin c'est la tangente.",
                intentions=["incomprehension"],
                pedagogie="autrement",
            )
        ],
    ),
    Case(
        "incompris-formule",
        "incompris",
        "je comprends pas la formule du taux",
        Expect(mentions=("taux", "f(a+h)", "différence", "pente")),
        [
            _d(
                "Le taux, c'est la différence des hauteurs f(a+h) − f(a), divisée par l'écart h : une pente.",
                intentions=["incomprehension"],
                cible="Comment se lit la formule du taux ?",
                montrer=["s1_t"],
            )
        ],
    ),
    Case(
        "incompris-ca",
        "incompris",
        "ça veut dire quoi ça ?",
        Expect(mentions=("limite", "taux", "tend")),
        [
            _d(
                "Ça veut dire qu'on regarde vers quelle valeur va le taux quand h tend vers 0 : c'est sa limite.",
                intentions=["incomprehension"],
                montrer=["s2_lim"],
            )
        ],
    ),
    # --- réponses à la question de l'étape ------------------------------------------------------
    Case(
        "reponse-juste",
        "reponse",
        "4",
        Expect(never=("faux", "non")),
        [_d("Oui, exactement : (9 − 1) / 2 = 4.", intentions=["reponse_eleve"], verdict="juste")],
        {**ANSWER, "verdict": "juste"},
    ),
    Case(
        "reponse-fausse",
        "reponse",
        "8",
        Expect(mentions=("divis", "2"), first_refused="réponse fausse dite juste"),
        [
            _d("Bravo, c'est ça !", intentions=["reponse_eleve"], verdict="faux"),
            _d(
                "Pas tout à fait : 9 − 1 = 8, mais il faut encore diviser par l'écart 2.",
                intentions=["reponse_eleve"],
                verdict="faux",
            ),
        ],
        {**ANSWER, "verdict": "faux"},
    ),
    Case(
        "reponse-juste-niee",
        "reponse",
        "quatre",
        Expect(first_refused="réponse juste dite fausse"),
        [
            _d("Non, recommence le calcul.", intentions=["reponse_eleve"], verdict="juste"),
            _d(
                "Oui : 8 divisé par 2, ça fait bien 4.",
                intentions=["reponse_eleve"],
                verdict="juste",
            ),
        ],
        {**ANSWER, "verdict": "juste"},
    ),
    Case(
        "reponse-presque",
        "reponse",
        "8 sur 3",
        Expect(mentions=("écart", "2", "3")),
        [
            _d(
                "Presque : l'écart entre 1 et 3, c'est 2, pas 3.",
                intentions=["reponse_eleve"],
                verdict="presque",
            )
        ],
        {**ANSWER, "verdict": "presque"},
    ),
    # --- contestation ---------------------------------------------------------------------------
    Case(
        "contestation-h-zero",
        "contestation",
        "mais si h vaut zéro on divise par zéro !",
        Expect(mentions=("zéro", "0", "jamais")),
        [
            _d(
                "Justement : h ne vaut jamais 0, il s'en approche seulement ; c'est pour ça qu'on prend une limite.",
                intentions=["objection"],
                cible="Si h vaut 0, on divise par 0 ?",
                montrer=["s2_lim"],
            )
        ],
    ),
    Case(
        "contestation-tableau",
        "contestation",
        "t'as écrit f(a+h) moins f(a), c'est pas l'inverse ?",
        Expect(mentions=("f(a+h)", "ordre", "droite")),
        [
            _d(
                "Non, c'est bien f(a+h) − f(a) : on part du point de droite moins celui de gauche, dans le même ordre que h.",
                intentions=["objection"],
                cible="L'ordre de f(a+h) − f(a) est-il juste ?",
                montrer=["s1_t"],
            )
        ],
    ),
    # --- demande d'exemple ----------------------------------------------------------------------
    Case(
        "exemple-oral",
        "exemple",
        "tu peux me donner un exemple ?",
        # R28 (retour 1): an example asked is written on the board, worked with numbers
        Expect(forme=("tableau",), first_refused="exemple demandé dit seulement à l'oral"),
        [
            _d(
                "Prends f(x) = x² en a = 1 : le taux vaut 2 + h, et quand h tend vers 0 il tend vers 2.",
                cible="Un exemple de limite du taux ?",
            ),
            _d(
                "Je te l'écris avec x² en a = 1.",
                forme="tableau",
                reprise="auto",
                ecrire="Exemple : f(x) = x², a = 1 ; taux = ((1+h)² − 1)/h = 2 + h ; quand h → 0, f'(1) = 2 : c'est la limite du taux de l'étape.",
                cible="Un exemple de limite du taux ?",
            ),
        ],
    ),
    Case(
        "exemple-tableau",
        "exemple",
        "tu peux le faire au tableau avec x² ?",
        Expect(forme=("tableau",)),
        [
            _d(
                "Je te l'écris avec x².",
                forme="tableau",
                ecrire="Taux de x² en 1 : ((1+h)² − 1)/h = 2 + h → 2",
                cible="Le calcul avec x² au tableau",
            )
        ],
    ),
    # --- hors sujet léger -----------------------------------------------------------------------
    Case(
        "hors-sujet-foot",
        "hors_sujet",
        "t'as vu le match hier ?",
        Expect(forme=("recentrer",)),
        [
            _d(
                "Je ne l'ai pas vu ! On revient à notre limite du taux.",
                intentions=["hors_sujet"],
                forme="recentrer",
            )
        ],
    ),
    Case(
        "hors-sujet-pause",
        "hors_sujet",
        "j'ai faim, on a bientôt fini ?",
        Expect(resume=("auto",), never=("?",)),
        [_d("Il reste deux étapes courtes après celle-ci.", intentions=["avancement"])],
    ),
    # --- commandes du tableau -------------------------------------------------------------------
    Case(
        "commande-efface-tout",
        "commande",
        "efface le tableau",
        Expect(wipe=True),
        [_d("D'accord.", intentions=["demande_action"], tableau=[{"nom": "effacer_tout"}])],
    ),
    Case(
        "commande-efface-courbe",
        "commande",
        "efface la courbe",
        Expect(erase=("s1_fig",)),
        [_d("D'accord.", intentions=["demande_action"], geste="effacer", effacer=["s1_fig"])],
    ),
    Case(
        "commande-etape-1",
        "commande",
        "recommence à l'étape 1",
        Expect(back_to=1, resume=("auto",)),
        [_d("D'accord.", intentions=["demande_action"], tableau=[{"nom": "etape", "etape": 1}])],
    ),
    Case(
        "commande-plus-gros",
        "commande",
        "écris plus gros",
        Expect(acts=("ecriture",)),
        [
            _d(
                "",
                intentions=["demande_action"],
                reponse="taire",
                tableau=[{"nom": "ecriture", "valeur": "plus"}],
            )
        ],
    ),
    Case(
        "commande-rouge",
        "commande",
        "mets la formule de la limite en rouge",
        Expect(acts=("couleur",)),
        [
            _d(
                "",
                intentions=["demande_action"],
                reponse="taire",
                tableau=[{"nom": "couleur", "cible": "s2_lim", "valeur": "rouge"}],
            )
        ],
    ),
    # --- enchaînements --------------------------------------------------------------------------
    Case(
        "chaine-pourquoi",
        "enchainement",
        "pourquoi on divise par h ?",
        Expect(mentions=("pente", "écart", "h")),
        [
            _d(
                "On divise la différence des hauteurs par l'écart h pour obtenir une pente.",
                cible="Pourquoi divise-t-on par h ?",
                montrer=["s1_t"],
            )
        ],
        suite=[
            Case(
                "chaine-pourquoi-2",
                "enchainement",
                "toujours pas compris",
                Expect(
                    never=(
                        "on divise la différence des hauteurs par l'écart h pour obtenir une pente",
                    ),
                    first_refused="redit une réponse",
                ),
                [
                    _d(
                        "On divise la différence des hauteurs par l'écart h pour obtenir une pente.",
                        intentions=["incomprehension"],
                    ),
                    _d(
                        "Pense à une route : monter de 6 mètres sur 3 mètres, c'est une pente de 2 ; le taux fait pareil avec h.",
                        intentions=["incomprehension"],
                        pedagogie="autrement",
                    ),
                ],
            ),
            Case(
                "chaine-pourquoi-3",
                "enchainement",
                "ah ok, on continue",
                Expect(resume=("auto",), silent=True),
                [_d("", intentions=["acquiescement"], reponse="taire", actions=["continuer"])],
            ),
        ],
    ),
    Case(
        "chaine-reponse",
        "enchainement",
        "8",
        Expect(mentions=("divis", "2")),
        [
            _d(
                "Pas tout à fait : il faut encore diviser par l'écart, 2.",
                intentions=["reponse_eleve"],
                verdict="faux",
            )
        ],
        {**ANSWER, "verdict": "faux"},
        suite=[
            Case(
                "chaine-reponse-2",
                "enchainement",
                "pourquoi c'est faux ?",
                Expect(mentions=("8", "diviser", "divis", "écart")),
                [
                    _d(
                        "Ton 8 est la différence des hauteurs ; le taux, c'est cette différence divisée par l'écart 2.",
                        cible="Pourquoi 8 est-il faux ?",
                    )
                ],
                {**ANSWER},
            ),
        ],
    ),
    # --- à côté de la question (10) ---------------------------------------------------------------
    _beside(
        "a-cote-limite",
        "c'est quoi la limite ici ?",
        "Le volume d'un cône se calcule avec la base, la hauteur et un tiers.",
        "Ici, la limite est la valeur vers laquelle va le taux quand h tend vers 0.",
        ("limite",),
    ),
    _beside(
        "a-cote-tangente",
        "comment on trouve la tangente ?",
        "Les fonctions affines ont toujours un graphe rectiligne et régulier.",
        "On prend la sécante et on fait tendre h vers 0 : sa position limite est la tangente.",
        ("tangente",),
    ),
    _beside(
        "a-cote-h-petit",
        "pourquoi h doit être petit ?",
        "Rappelle-toi que toute fonction dérivable reste continue sur son domaine.",
        "Plus h est petit, plus la sécante colle à la courbe près de a : c'est ce qu'on veut mesurer.",
        ("petit", "h"),
    ),
    _beside(
        "a-cote-secante",
        "la sécante passe par quels points ?",
        "Retiens surtout la notation de Lagrange avec le prime au-dessus.",
        "La sécante passe par les points d'abscisses a et a+h de la courbe.",
        ("points", "a+h"),
    ),
    _beside(
        "a-cote-numerateur",
        "le haut de la fraction ça représente quoi ?",
        "Le calcul intégral sera vu dans un chapitre ultérieur du programme.",
        "Le haut de la fraction, f(a+h) − f(a), c'est la différence des hauteurs entre les deux points.",
        ("haut", "hauteurs", "différence"),
    ),
    _beside(
        "a-cote-derivee-x2",
        "ça donne quoi pour x au carré ?",
        "Les suites géométriques ont une raison constante multipliée chaque terme.",
        "Pour x au carré en a, le taux vaut 2a + h, donc la dérivée vaut 2a.",
        ("carré", "2a"),
    ),
    _beside(
        "a-cote-signe",
        "si la pente est négative ça veut dire quoi ?",
        "Retiens que la formule du taux comporte toujours une fraction écrite proprement.",
        "Une pente négative veut dire que la fonction descend autour de ce point.",
        ("négative", "descend"),
    ),
    _beside(
        "a-cote-incompris",
        "je comprends pas",
        "Les fonctions trigonométriques sinus et cosinus oscillent régulièrement.",
        "Je reprends la dernière idée : quand h tend vers 0, la sécante devient la tangente.",
        ("sécante", "tangente"),
    ),
    _beside(
        "a-cote-figure",
        "sur le dessin c'est où le point a+h ?",
        "Les équations du second degré ont parfois deux solutions réelles distinctes.",
        "Sur la courbe, le point a+h est le deuxième point de la sécante, à droite de a.",
        ("droite", "point", "a+h"),
    ),
    _beside(
        "a-cote-unite",
        "le taux il a une unité ?",
        "La dérivabilité implique toujours la continuité, jamais l'inverse.",
        "Oui : le taux s'exprime en unité de f divisée par unité de x, comme une vitesse.",
        ("unité",),
    ),
    # --- annonces et point de reprise (10) ------------------------------------------------------
    Case(
        "annonce-efface-rien",
        "annonce",
        "efface la sécante",
        Expect(erase=("s1_fig",), first_refused="effacement annoncé"),
        [
            _d("J'efface la sécante.", intentions=["demande_action"]),
            _d("D'accord.", intentions=["demande_action"], geste="effacer", effacer=["s1_fig"]),
        ],
    ),
    Case(
        "annonce-ecrit-oral",
        "annonce",
        "tu peux écrire la formule de la dérivée ?",
        Expect(forme=("tableau",), first_refused="écriture annoncée"),
        [
            _d("Je l'écris : f'(a) est la limite du taux.", intentions=["demande_action"]),
            _d(
                "Voilà la formule.",
                intentions=["demande_action"],
                forme="tableau",
                ecrire="f'(a) = lim_{h→0} (f(a+h) − f(a))/h",
            ),
        ],
    ),
    Case(
        "annonce-montre-rien",
        "annonce",
        "elle est où la formule du taux ?",
        Expect(first_refused="élément montré"),
        [
            _d(
                "Je te montre la formule du taux, en haut du tableau.",
                cible="Où est la formule du taux ?",
            ),
            _d(
                "Je te montre la formule du taux, en haut du tableau.",
                cible="Où est la formule du taux ?",
                montrer=["s1_t"],
            ),
        ],
    ),
    Case(
        "annonce-montre-absent",
        "annonce",
        "montre-moi la tangente",
        Expect(first_refused="montrer un élément absent"),
        [
            _d("Regarde au tableau la tangente.", montrer=["s3_tan"]),
            _d(
                "La tangente n'est pas encore dessinée : elle arrive à la fin de cette étape, sur la courbe.",
                cible="Où est la tangente ?",
            ),
        ],
    ),
    Case(
        "annonce-retour-faux",
        "annonce",
        "on peut revenir au taux d'accroissement ?",
        Expect(first_refused="retour annoncé"),
        [
            _d(
                "Je reviens à l'étape 1 pour revoir le taux.",
                cible="Revoir le taux d'accroissement",
            ),
            _d("D'accord.", intentions=["demande_action"], tableau=[{"nom": "etape", "etape": 1}]),
        ],
    ),
    Case(
        "reprise-mauvaise-etape",
        "annonce",
        "c'est quoi f prime ?",
        Expect(mentions=("dérivée", "f'"), first_refused="à l'étape 3"),
        [
            _d(
                "f prime, c'est la dérivée de f : la limite du taux.",
                transition="On reprend l'étape 3.",
            ),
            _d(
                "f prime, c'est la dérivée de f : la limite du taux.",
                transition="On reprend la limite du taux.",
            ),
        ],
    ),
    Case(
        "reprise-etape-suivante",
        "annonce",
        "pourquoi on note f'(a) ?",
        Expect(first_refused="reprise annoncée à l'étape suivante"),
        [
            _d(
                "C'est la notation de Lagrange pour la dérivée en a.",
                transition="On passe à l'étape suivante.",
            ),
            _d(
                "C'est la notation de Lagrange pour la dérivée en a.",
                transition="Je reprends où on en était.",
                cible="Pourquoi la notation f'(a) ?",
            ),
        ],
    ),
    Case(
        "etape-absente",
        "annonce",
        "il y a combien d'étapes ?",
        Expect(mentions=("4", "quatre", "deux"), first_refused="étape 7 absente"),
        [
            _d("On verra ça à l'étape 7.", intentions=["avancement"]),
            _d(
                "Quatre étapes en tout : on est à la deuxième, il en reste deux après.",
                intentions=["avancement"],
            ),
        ],
    ),
    Case(
        "annonce-retour-debut",
        "annonce",
        "c'est quoi déjà le taux ?",
        Expect(mentions=("pente", "taux"), first_refused="retour annoncé à l'étape 1"),
        [
            _d(
                "Je reprends depuis le début : le taux mesure une pente.",
                cible="Qu'est-ce que le taux ?",
            ),
            _d(
                "Le taux, c'est la pente de la sécante entre a et a+h.",
                cible="Qu'est-ce que le taux ?",
                montrer=["s1_t"],
            ),
        ],
    ),
    Case(
        "tableau-vide",
        "annonce",
        "tu peux expliquer la dérivée ?",
        Expect(first_refused="renvoi au tableau"),
        [
            _d(
                "Comme c'est écrit au tableau, la dérivée est la limite du taux.",
                cible="Qu'est-ce que la dérivée ?",
            ),
            _d(
                "La dérivée en a, c'est la limite du taux d'accroissement quand h tend vers 0.",
                cible="Qu'est-ce que la dérivée ?",
            ),
        ],
        {"tableau": [], "fini": ""},
    ),
    Case(
        "annonce-question-auto",
        "annonce",
        "c'est la même chose que la vitesse ?",
        # R49: an answer to his question never ends on a question: the code takes it out and
        # the lesson goes on (before: « Tu vois le lien ? » kept, the lesson waited)
        Expect(resume=("auto",), never=("tu vois",), repaired="question finale"),
        [
            _d(
                "Oui, une vitesse est une dérivée : celle de la position par rapport au temps. Tu vois le lien ?",
                intentions=["question_cours"],
                reprise="attendre",
                cible="La dérivée est-elle une vitesse ?",
            )
        ],
    ),
]

# --- R16 : une demande se rapporte à l'échange qui vient d'avoir lieu ---------------------------
SPEED = "c'est quoi la vitesse moyenne ?"
SPEED_SAID = "La vitesse moyenne, c'est la distance parcourue divisée par la durée : c'est le taux d'accroissement de la position entre deux instants."
SPEED_TARGET = "Qu'est-ce que la vitesse moyenne ?"
SPEED_WRITE = "Vitesse moyenne = distance parcourue ÷ durée : le taux d'accroissement de la position entre deux instants."
ASK_BOTH = "Tu veux que j'écrive l'explication sur la vitesse moyenne, ou toute l'étape ?"


def _explained(
    name: str,
    suite: list[Case],
    heard: str = SPEED,
    said: str = SPEED_SAID,
    target: str = SPEED_TARGET,
) -> Case:
    """R16: the head of a chain: a question of the student answered orally."""
    return Case(
        name, "referent", heard, Expect(forme=("orale",)), [_d(said, cible=target)], suite=suite
    )


def _board(write: str, porte: str = "reponse", target: str = "", **more: Any) -> dict:
    """R16: a decision that writes on an annex page."""
    return _d(
        "Je te l'écris au tableau.",
        intentions=["demande_action"],
        forme="tableau",
        geste="ecrire",
        ecrire=write,
        porte=porte,
        cible=target,
        **more,
    )


def _doubt(**more: Any) -> dict:
    """R16: the short question that names both choices, nothing else."""
    return _d(
        ASK_BOTH,
        intentions=["demande_action"],
        reponse="preciser",
        reprise="attendre",
        porte="doute",
        **more,
    )


ON_SPEED = Expect(forme=("tableau",), about="reponse", writes=("vitesse moyenne",))

REFERENT_CASES: list[Case] = [
    _explained(
        "ref-ouvre",
        [
            Case(
                "ref-ouvre-2",
                "referent",
                "ouvre au tableau",
                Expect(
                    forme=("tableau",),
                    about="reponse",
                    writes=("vitesse moyenne",),
                    first_refused="tableau sans les mots de la dernière réponse",
                ),
                [
                    _board(
                        "Toute l'étape : la limite du taux quand h tend vers 0, puis la tangente.",
                        target="la vitesse moyenne",
                    ),
                    _board(SPEED_WRITE, target="la vitesse moyenne"),
                ],
            )
        ],
    ),
    _explained(
        "ref-ecris",
        [
            Case(
                "ref-ecris-2",
                "referent",
                "écris-le",
                Expect(
                    forme=("tableau",),
                    about="reponse",
                    writes=("écart h",),
                    first_refused="plan réécrit",
                ),
                [
                    _board(
                        "La différence des hauteurs divisée par l'écart h : une pente.",
                        target="pourquoi on divise par h",
                        reprise="replanifier",
                        plan=["Le taux d'accroissement", "La limite du taux", "À retenir"],
                    ),
                    _board(
                        "Taux = différence des hauteurs ÷ écart h : c'est une pente.",
                        target="pourquoi on divise par h",
                    ),
                ],
            )
        ],
        heard="pourquoi on divise par h ?",
        said="On divise la différence des hauteurs par l'écart h pour obtenir une pente.",
        target="Pourquoi divise-t-on par h ?",
    ),
    _explained(
        "ref-schema",
        [
            Case(
                "ref-schema-2",
                "referent",
                "fais un schéma",
                Expect(forme=("tableau",), about="reponse", writes=("sécante",)),
                [
                    _board(
                        "Schéma : la sécante entre a et a+h qui pivote vers la tangente quand h tend vers 0.",
                        target="la sécante qui devient la tangente",
                    )
                ],
            )
        ],
        heard="pourquoi la sécante devient la tangente ?",
        said="Quand h tend vers 0, les deux points de la sécante se rapprochent : elle finit par toucher la courbe en un seul point, c'est la tangente.",
        target="Pourquoi la sécante devient-elle la tangente ?",
    ),
    _explained(
        "ref-reexplique",
        [
            Case(
                "ref-reexplique-2",
                "referent",
                "réexplique",
                Expect(
                    forme=("orale",),
                    about="reponse",
                    mentions=("limite",),
                    first_refused="« autrement » réexplique l'étape",
                ),
                [
                    _d(
                        "Je te réexplique autrement.",
                        intentions=["incomprehension"],
                        forme="autrement",
                        porte="reponse",
                    ),
                    _d(
                        "Autrement dit : la limite, c'est la valeur dont le taux se rapproche sans fin quand h devient tout petit.",
                        intentions=["incomprehension"],
                        pedagogie="autrement",
                        cible="Qu'est-ce qu'une limite ?",
                        porte="reponse",
                    ),
                ],
            )
        ],
        heard="c'est quoi une limite exactement ?",
        said="Une limite, c'est la valeur dont le taux s'approche quand h devient minuscule.",
        target="Qu'est-ce qu'une limite ?",
    ),
    _explained(
        "ref-doute",
        [
            Case(
                "ref-doute-2",
                "referent",
                "tu peux le mettre au tableau ?",
                Expect(
                    forme=("orale",),
                    resume=("attendre",),
                    about="doute",
                    mentions=("ou toute l'étape",),
                    first_refused="question de précision avec une action",
                ),
                [
                    _doubt(forme="tableau", geste="ecrire", ecrire=SPEED_WRITE),
                    _doubt(),
                ],
            ),
            Case(
                "ref-doute-3",
                "referent",
                "l'explication",
                ON_SPEED,
                [_board(SPEED_WRITE, target="la vitesse moyenne")],
            ),
        ],
    ),
    _explained(
        "ref-flou",
        [
            Case(
                "ref-flou-2",
                "referent",
                "écris ça",
                Expect(resume=("attendre",), about="doute"),
                [_doubt()],
            ),
            Case(
                "ref-flou-3",
                "referent",
                "euh je sais pas, comme tu veux",
                Expect(
                    forme=("tableau",),
                    about="reponse",
                    writes=("vitesse moyenne",),
                    first_refused="question de précision déjà posée",
                ),
                [_doubt(), _board(SPEED_WRITE, target="la vitesse moyenne")],
            ),
        ],
    ),
    _explained(
        "ref-toute-etape",
        [
            Case(
                "ref-toute-etape-2",
                "referent",
                "ouvre au tableau",
                Expect(resume=("attendre",), about="doute"),
                [_doubt()],
            ),
            Case(
                "ref-toute-etape-3",
                "referent",
                "toute l'étape",
                Expect(forme=("tableau",), about="etape", writes=("limite",)),
                [
                    _board(
                        "L'étape 2 : la limite du taux d'accroissement quand h tend vers 0.",
                        porte="etape",
                        target="toute l'étape 2",
                    )
                ],
            ),
        ],
    ),
    _explained(
        "ref-ancienne",
        [
            Case(
                "ref-ancienne-2",
                "referent",
                "ok merci",
                Expect(silent=True),
                [_d("", intentions=["acquiescement"], reponse="taire")],
            ),
            Case(
                "ref-ancienne-3",
                "referent",
                "écris-le au tableau",
                Expect(
                    forme=("tableau",),
                    about="etape",
                    writes=("2x",),
                    first_refused="date de plus de 2 tours",
                ),
                [
                    _board(SPEED_WRITE, target="la vitesse moyenne"),
                    _board(
                        "La dérivée de x² : ((x+h)² − x²) / h = 2x + h, qui tend vers 2x.",
                        porte="etape",
                        target="l'étape sur la dérivée de x²",
                    ),
                ],
                {"etape": 3, "titre": PLAN[2], "restantes": PLAN[3:]},
            ),
        ],
    ),
]
CASES += REFERENT_CASES

# R28 (essai du 12/12, DECISIONS 12/12 1 h 15): « je sais pas », a real sentence never left
# without an answer, a request with two meanings asked back, another notion with 3 steps
R28_CASES: list[Case] = [
    Case(
        "r28-sais-pas",
        "sais_pas",
        "je sais pas",
        Expect(
            resume=("attendre",),
            never=("pas la question", "hors sujet"),
            first_refused="jamais hors sujet",
        ),
        [
            _d("Revenons à la leçon.", intentions=["hors_sujet"], forme="recentrer"),
            _d(
                "Commence par calculer le carré de 3, puis celui de 1 : combien d'écart ?",
                intentions=["reponse_eleve"],
                reprise="attendre",
                verdict="faux",
            ),
        ],
        ANSWER,
    ),
    Case(
        "r28-jamais-taire",
        "taire",
        "attends j'ai pas compris pourquoi on divise par h",
        Expect(silent=False, first_refused="taire pour une vraie phrase"),
        [
            _d("", intentions=["incomprehension"], reponse="taire", reprise="auto"),
            _d(
                "On divise par h pour avoir l'écart des images par unité de x : c'est une pente.",
                intentions=["incomprehension"],
                cible="Pourquoi on divise par h ?",
                transition="On reprend.",
            ),
        ],
    ),
    Case(
        "r28-derivee-double",
        "deux_sens",
        "explique-moi la dérivée double",
        Expect(
            resume=("attendre",),
            mentions=("seconde",),
            first_refused="question de précision sans ses 2 réponses rapides",
        ),
        [
            _d(
                "Tu veux la dérivée seconde, ou la dérivée de la fonction double ?",
                intentions=["question_cours"],
                reponse="preciser",
                reprise="attendre",
            ),
            _d(
                "Tu veux la dérivée seconde, ou la dérivée de la fonction double ?",
                intentions=["question_cours"],
                reponse="preciser",
                reprise="attendre",
                reponses_rapides=["La dérivée seconde", "La fonction double"],
            ),
        ],
    ),
    Case(
        "r28-autre-notion",
        "replan",
        "explique plutôt la dérivée seconde",
        Expect(resume=("replanifier",)),
        [
            _d(
                "D'accord, on passe à la dérivée seconde.",
                intentions=["demande_action"],
                reprise="replanifier",
                plan=["La dérivée seconde"],
                titre="La dérivée seconde",
            )
        ],
    ),
]
CASES += R28_CASES

# R32 (trial of 12/12 at 5 h 55): « c'est bon, explique-moi plutôt la double dérivée » in the
# middle of a step: the question of precision was refused twice (« autre notion demandée »),
# then « un souci technique »
R32_CASES: list[Case] = [
    Case(
        "r32-plutot-derivee-double",
        "deux_sens",
        "c'est bon, explique-moi plutôt la double dérivée",
        Expect(resume=("attendre",), mentions=("seconde",), once=True),
        [
            _d(
                "Tu veux la dérivée seconde, ou la dérivée de la fonction double ?",
                intentions=["demande_action"],
                reponse="preciser",
                reprise="attendre",
                reponses_rapides=["La dérivée seconde", "La fonction double"],
            ),
        ],
    ),
]
CASES += R32_CASES

# R29 (banc réel R28 du 12/12 à 2 h): the decisions the real model gave, refused or asked
# again for nothing; the replies take up the model's (the first decisions were not logged:
# rebuilt from the cause and the answer kept)
DIVIDE = "attends j'ai pas compris pourquoi on divise par h"
R29_CASES: list[Case] = [
    Case(
        "r29-derivee-double-reel",
        "deux_sens",
        "explique-moi la dérivée double",
        Expect(resume=("attendre",), mentions=("seconde",), once=True),
        [
            _d(
                "Tu veux la dérivée seconde, ou la dérivée de la fonction double ?",
                intentions=["question_cours"],
                reponse="preciser",
                reprise="attendre",
                compris="explique-moi la dérivée seconde",
                reponses_rapides=["La dérivée seconde", "La fonction double"],
            ),
        ],
    ),
    Case(
        "r29-sais-pas-indice-auto",
        "sais_pas",
        "je sais pas",
        Expect(
            resume=("attendre",),
            never=("pas la question", "hors sujet"),
            once=True,
            repaired="reprise auto",
        ),
        [
            _d(
                "Pas de souci. Commence par f(3) et f(1) : combien vaut leur écart ?",
                intentions=["reponse_eleve"],
                reprise="auto",
                verdict="faux",
                pedagogie="piste",
                transition="On reprend.",
            ),
        ],
        ANSWER,
    ),
    Case(
        "r29-attends-on-attend",
        "taire",
        DIVIDE,
        Expect(silent=False, never=("on attend",), once=True, repaired="« on attend »"),
        [
            _d(
                "On attend. Diviser par h, c'est calculer une pente : on mesure combien f "
                "change pour un pas de h.",
                intentions=["incomprehension"],
                reprise="attendre",
                cible="Pourquoi on divise par h ?",
                actions=["pause"],
            ),
        ],
    ),
    Case(
        "r29-attends-pause-muette",
        "taire",
        DIVIDE,
        Expect(silent=False, first_refused="taire pour une vraie phrase"),
        [
            _d(
                "",
                intentions=["incomprehension"],
                reponse="taire",
                reprise="hold",
                actions=["pause"],
            ),
            _d(
                "Diviser par h donne la pente : l'écart des images pour un pas de h.",
                intentions=["incomprehension"],
                reprise="attendre",
                cible="Pourquoi on divise par h ?",
                verifie="C'est plus clair ?",
            ),
        ],
    ),
    Case(
        "r29-compris-reformule",
        "taire",
        DIVIDE,
        Expect(silent=False, mentions=("pente",), once=True),
        [
            _d(
                "Tu n'as pas compris pourquoi on divise par h : c'est pour avoir une pente, "
                "l'écart des images pour un pas de h.",
                intentions=["incomprehension"],
                compris="Pourquoi on divise par h ?",
                cible="Pourquoi on divise par h ?",
                transition="On reprend.",
            ),
        ],
    ),
]
CASES += R29_CASES


def all_cases() -> list[Case]:
    out: list[Case] = []
    for c in CASES:
        out.append(c)
        out.extend(c.suite)
    return out


def _low(text: str) -> str:
    return coherence.flat(text)


def failures(case: Case, found: Decision, state: PresentationState, real: bool) -> list[str]:
    """The properties the answer breaks ([] : all hold)."""
    e = case.expect
    bad: list[str] = []
    if found.ok != e.ok:
        return [f"ok={found.ok} ({found.cause})"]
    said = _low(" ".join([found.said(), found.reprise]))
    if e.forme and found.forme not in e.forme:
        bad.append(f"forme {found.forme}")
    if e.resume and found.resume not in e.resume:
        bad.append(f"reprise {found.resume}")
    if e.mentions and not any(_low(m) in said for m in e.mentions):
        bad.append(f"ne parle pas de {'/'.join(e.mentions)}")
    for w in e.never:
        if _low(w) in said:
            bad.append(f"dit « {w} »")
    if e.back_to is not None and found.back_to != e.back_to:
        bad.append(f"retour {found.back_to}")
    if e.wipe is not None and found.wipe != e.wipe:
        bad.append(f"effacer tout {found.wipe}")
    if e.erase and not set(e.erase) <= set(found.erase):
        bad.append(f"efface {found.erase}")
    if e.acts and not set(e.acts) <= {a.get("nom") for a in found.acts}:
        bad.append(f"actions {[a.get('nom') for a in found.acts]}")
    if e.about is not None and found.about != e.about:
        bad.append(f"porte {found.about or 'rien'} au lieu de {e.about}")
    if e.writes and not any(_low(w) in _low(found.write) for w in e.writes):
        bad.append(f"n'écrit pas {'/'.join(e.writes)} ({found.write[:60]!r})")
    if e.silent is not None and (not found.said()) != e.silent:
        bad.append("silence attendu" if e.silent else "rien dit")
    # always: no question left hanging while the lesson resumes, a known verdict kept
    if found.said().rstrip().endswith("?") and found.resume == "auto":
        bad.append("question posée avec la reprise auto")
    if state.verdict and "reponse_eleve" in found.intentions and found.verdict != state.verdict:
        bad.append(f"verdict {found.verdict} au lieu de {state.verdict}")
    if e.once and found.failed is not None:
        bad.append(f"redemandée ({traces.control_of(found.failed.cause)})")
    if not real and e.repaired and not any(r.startswith(e.repaired) for r in found.repairs):
        bad.append(f"non réparée ({e.repaired})")
    if not real and e.first_refused:
        cause = found.failed.cause if found.failed is not None else ""
        if e.first_refused not in cause:
            bad.append(
                f"1re décision non refusée pour « {e.first_refused} » ({cause or 'acceptée'})"
            )
    return bad


def _turn(case: Case, found: Decision) -> Turn:
    return Turn(eleve=case.heard, tuteur=found.said()[:600])


PLAN_IDS = [f"s{i + 1}" for i in range(len(PLAN))]


def _step(state: PresentationState) -> str:
    return f"s{state.etape}" if state.etape else ""


async def play(
    case: Case, spec, llm, before: list[Turn], real: bool, book: dict | None = None
) -> tuple[Decision, PresentationState]:
    state = base_state(**case.state)
    if before:
        state = state.model_copy(update={"echanges": list(before)[-4:]})
    if book is not None and "dernier" not in case.state:  # R16: as the lesson keeps it
        state = state.model_copy(
            update={
                "dernier": referent.last_exchange(book, _step(state), PLAN_IDS),
                "precision": referent.pending(book),
            }
        )
    if not real:
        from app.providers.simulated import ScriptedLLM

        llm = ScriptedLLM(replies=[json.dumps(r, ensure_ascii=False) for r in case.replies])
    found = await decide(
        case.heard,
        statement=STATEMENT,
        plan=PLAN,
        step_title=state.titre,
        sentence=state.dites[-1] if state.dites else "",
        spec=spec,
        llm=llm,
        board=[(v.id, v.sens, v.type) for v in state.tableau],
        state=state,
    )
    return found, state


async def run(
    real: bool = False, only: str = "", out=None
) -> list[tuple[Case, list[str], Decision]]:
    """Plays every case (or those whose name contains `only`); one line each, then a summary."""
    out = out or sys.stdout
    from app.config import get_settings
    from app.providers.llm import get_llm
    from app.providers.registry import get_registry

    settings = get_settings()
    spec = get_registry(settings).get(settings.role_echanges)
    llm = None
    if real:
        override = settings.llm_provider.strip().lower()
        llm = get_llm(
            provider=spec.provider
            if override in ("registre", "simule", "simulated", "")
            else override
        )
    results: list[tuple[Case, list[str], Decision]] = []
    cost = 0.0
    for head in CASES:
        chain = [head, *head.suite]
        if only and not any(only in c.name for c in chain):
            continue
        before: list[Turn] = []
        book: dict = {}
        for case in chain:
            found, state = await play(case, spec, llm, before, real, book)
            referent.count(book)
            referent.record(book, case.heard, found, _step(state), PLAN_IDS)
            bad = failures(case, found, state, real)
            cost += found.cost_usd + (found.failed.cost_usd if found.failed else 0.0)
            results.append((case, bad, found))
            mark = "OK " if not bad else "ÉCHEC"
            retry = traces.retry_of(found)  # R29: the control that refused the 1st decision
            redo = f" (redemandée : {retry['controle']})" if retry else ""
            if found.repairs:
                redo += f" (réparée : {'; '.join(found.repairs)})"
            print(
                f"{mark} {case.family:13} {case.name:26} {found.latency_s:5.2f} s{redo} | "
                f"{found.said()[:90]!r}" + (f" | {'; '.join(bad)}" if bad else ""),
                file=out,
            )
            before.append(_turn(case, found))
    failed = [r for r in results if r[1]]
    redone = sum(1 for r in results if r[2].failed is not None)
    for case, _, found in results:  # R29: the cause of each decision asked again, in full
        if (retry := traces.retry_of(found)) is not None:
            print(f"  {case.name} redemandée par {retry['controle']} : {retry['cause']}", file=out)
    print(
        f"\n{len(results) - len(failed)}/{len(results)} cas tenus, {redone} redemandés, "
        f"coût {cost:.4f} $ ({'modèle réel' if real else 'simulé'})",
        file=out,
    )
    return results


# --- V2: the same cases on the speech path (`--mode parole`) ---------------------------------


def speech_of(reply: dict) -> str:
    """The free speech (a) a decision of the former contract stands for: what it said."""
    if reply.get("reponse") == "taire":
        return ""
    parts = [reply.get("dit", "")]
    if reply.get("forme", "orale") == "orale":
        parts.append(reply.get("verifie", ""))
    return " ".join(p for p in parts if p).strip()


def _context(case: Case, state: PresentationState) -> Any:
    from app.generation import sais_pas
    from app.generation.parole import Context

    # « je sais pas » to the question awaited, as the route reads it (V2b)
    dont_know = bool(state.question) and sais_pas.dont_know(case.heard)
    return Context(
        heard=case.heard,
        statement=STATEMENT,
        plan=PLAN,
        step_title=state.titre,
        sentence=state.dites[-1] if state.dites else "",
        board=[(v.id, v.sens, v.type) for v in state.tableau],
        state=state,
        dont_know=dont_know,
    )


@dataclass
class _Failing:
    """A model whose call fails (a replayed escalation that failed for real)."""

    why: str
    ttft_s: float = 0.0

    async def complete(self, request: Any) -> Any:
        await asyncio.sleep(self.ttft_s)
        raise RuntimeError(self.why)


def replayed(reply: dict, scale: float = 1.0) -> tuple[Any, Any, Any]:
    """V2b: the models of one case replayed from the answers of a real bench (fixture): the
    speech (its text, when its first words came), the actions of Haiku and the escalation
    (its answer, or the error it gave), each at its real pace (`scale`: faster in the tests)."""
    from app.providers.simulated import ScriptedLLM

    speech = ScriptedLLM(replies=[reply["parole"]], ttft_s=reply.get("parole_s", 0.0) * scale)
    acting = ScriptedLLM(
        replies=[json.dumps(reply.get("actions", {}), ensure_ascii=False)],
        ttft_s=reply.get("actions_s", 0.0) * scale,
    )
    esc = reply.get("escalade")
    escalade: Any = None
    if isinstance(esc, dict) and "erreur" in esc:
        escalade = _Failing(esc["erreur"], esc.get("s", 0.0) * scale)
    elif isinstance(esc, dict):
        escalade = ScriptedLLM(
            replies=[json.dumps(esc.get("actions", {}), ensure_ascii=False)],
            ttft_s=esc.get("s", 0.0) * scale,
        )
    return speech, acting, escalade


async def play_parole(
    case: Case,
    models: Any,
    before: list[Turn],
    real: bool,
    book: dict | None = None,
    replay: dict | None = None,
) -> tuple[Any, PresentationState]:
    """V2: one case on the speech path. Simulated: (a) says what the case's last decision said,
    (b) decides what it carried out (the first, often wrong decision of the decision path has
    no equivalent: nothing is refused, nothing is asked again)."""
    from app.generation import tour_parole

    state = base_state(**case.state)
    if before:
        state = state.model_copy(update={"echanges": list(before)[-4:]})
    if book is not None and "dernier" not in case.state:
        state = state.model_copy(
            update={
                "dernier": referent.last_exchange(book, _step(state), PLAN_IDS),
                "precision": referent.pending(book),
            }
        )
    speech, acting, escalade = models
    if replay is not None:
        said, does, esc = replayed(replay, replay.get("_scale", 1.0))
        speech, acting = (speech[0], said), (acting[0], does)
        escalade = (escalade[0], esc) if escalade and esc is not None else escalade
    elif not real:
        from app.generation.actes import from_legacy
        from app.providers.simulated import ScriptedLLM

        last = case.replies[-1] if case.replies else {}
        said = ScriptedLLM(replies=[speech_of(last)])
        acts = json.dumps(from_legacy(last, case.heard), ensure_ascii=False)
        does = ScriptedLLM(replies=[acts, acts])  # Haiku, then the escalation if any
        speech, acting = (speech[0], said), (acting[0], does)
        escalade = (escalade[0], does) if escalade else None
    found = None
    async for kind, value in tour_parole.run(_context(case, state), speech, acting, escalade):
        if kind == "fin":
            found = value
    return found, state


_ORAL = {"orale": "oral", "recentrer": "oral", "tableau": "ecrit", "autrement": "ecrit"}


def _draws(heard: str) -> bool:
    """R36: the request explains (the speech path adds a schema written by the mini-step)."""
    from app.generation import forme

    return forme.explanation_asked(heard)


def failures_parole(case: Case, outcome: Any, state: PresentationState) -> list[str]:
    """The properties of the case on the speech path ([]: all hold): the words said, the
    actions done, and never a decision asked again."""
    from app.generation import parole

    e = case.expect
    found: Decision = outcome.decision
    bad: list[str] = []
    if found.ok != e.ok:
        return [f"ok={found.ok} ({found.cause})"]
    said = _low(found.said())
    formes = e.forme
    if formes == ("orale",) and _draws(case.heard):
        # R36 (DECISIONS 13/12 20 h 30): on the speech path, an answer that explains draws (a
        # mini-step with a schema, the voice starting at once)
        formes = ("tableau",)
    if formes and _ORAL.get(found.forme, found.forme) not in {_ORAL.get(f, f) for f in formes}:
        bad.append(f"forme {found.forme}")
    if e.resume and found.resume not in e.resume:
        bad.append(f"reprise {found.resume}")
    if e.mentions and not any(_low(m) in said for m in e.mentions):
        bad.append(f"ne parle pas de {'/'.join(e.mentions)}")
    for w in e.never:
        if _low(w) in said:
            bad.append(f"dit « {w} »")
    if e.back_to is not None and found.back_to != e.back_to:
        bad.append(f"retour {found.back_to}")
    if e.wipe is not None and found.wipe != e.wipe:
        bad.append(f"effacer tout {found.wipe}")
    erased = {a.get("cible") for a in found.acts if a.get("nom") == "effacer"} | set(found.erase)
    if e.erase and not set(e.erase) <= erased:
        bad.append(f"efface {sorted(x for x in erased if x)}")
    if e.acts and not set(e.acts) <= {a.get("nom") for a in found.acts}:
        bad.append(f"actions {[a.get('nom') for a in found.acts]}")
    if e.about is not None and e.about != "doute" and found.about != e.about:
        bad.append(f"porte {found.about or 'rien'} au lieu de {e.about}")
    if e.writes and not any(_low(w) in _low(found.write) for w in e.writes):
        bad.append(f"n'écrit pas {'/'.join(e.writes)} ({found.write[:60]!r})")
    if e.silent is not None and (not found.said()) != e.silent:
        bad.append("silence attendu" if e.silent else "rien dit")
    # always: a question waits, no action announced by the speech, a known verdict kept,
    # never a decision asked again (one call for the speech, one for the actions + escalation)
    if found.said().rstrip().endswith("?") and found.resume == "auto":
        bad.append("question posée avec la reprise auto")
    for sentence in outcome.said:
        if any(p.search(_low(sentence)) for p in parole._ANNOUNCES):
            bad.append(f"action annoncée par la parole : « {sentence[:50]} »")
    if outcome.said and state.verdict and parole.verdict_against(outcome.said[0], state.verdict):
        bad.append(f"verdict {state.verdict} contredit")
    if found.reponse == "preciser" and len(found.quick) < 2:  # R2 (revue): by construction
        bad.append("question « X ou Y ? » sans ses 2 réponses rapides")
    acted = outcome.acted
    if acted is not None and acted.calls > (2 if acted.escalated or acted.tried else 1):
        bad.append(f"redemandée ({acted.calls} appels pour les actions)")
    return bad


async def run_parole(
    real: bool = False, only: str = "", out=None, replay: dict | None = None
) -> list[tuple[Case, list[str], Any]]:
    """V2: every case (or those whose name contains `only`) on the speech path; `replay`
    (V2b): the answers of a real bench, by case name, replayed instead of the models."""
    out = out or sys.stdout
    from app.config import get_settings
    from app.providers.llm import get_llm
    from app.providers.registry import get_registry

    settings = get_settings()
    registry = get_registry(settings)
    override = settings.llm_provider.strip().lower()

    def pair(name: str) -> tuple[Any, Any]:
        spec = registry.get(name)
        if not real:
            return spec, None
        keep = override in ("registre", "simule", "simulated", "")
        return spec, get_llm(provider=spec.provider if keep else override)

    escalade = settings.role_actions_escalade.strip()
    models = (
        pair(settings.role_parole),
        pair(settings.role_actions),
        pair(escalade) if escalade else None,
    )
    results: list[tuple[Case, list[str], Any]] = []
    cost = 0.0
    calls = 0
    for head in CASES:
        chain = [head, *head.suite]
        if only and not any(only in c.name for c in chain):
            continue
        if replay is not None and not any(c.name in replay for c in chain):
            continue
        before: list[Turn] = []
        book: dict = {}
        for case in chain:
            again = replay.get(case.name) if replay is not None else None
            outcome, state = await play_parole(case, models, before, real, book, again)
            found = outcome.decision
            referent.count(book)
            referent.record(book, case.heard, found, _step(state), PLAN_IDS)
            bad = failures_parole(case, outcome, state)
            cost += found.cost_usd
            calls += outcome.calls
            results.append((case, bad, outcome))
            mark = "OK " if not bad else "ÉCHEC"
            ms = outcome.ms
            times = (
                f"{ms.get('premiere_phrase', 0) / 1000:4.2f}/{ms.get('actions', 0) / 1000:4.2f} s"
            )
            more = f" (réparée : {'; '.join(outcome.repairs)})" if outcome.repairs else ""
            if outcome.acted is not None and outcome.acted.escalated:
                more += " (escalade)"
            print(
                f"{mark} {case.family:13} {case.name:26} {times}{more} | "
                f"{found.said()[:90]!r}" + (f" | {'; '.join(bad)}" if bad else ""),
                file=out,
            )
            before.append(_turn(case, found))
    failed = [r for r in results if r[1]]
    print(
        f"\n{len(results) - len(failed)}/{len(results)} cas tenus, 0 redemandé, {calls} appels, "
        f"coût {cost:.4f} $ ({'modèles réels' if real else 'rejeu' if replay else 'simulé'}, "
        "mode parole)",
        file=out,
    )
    return results


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Banc des interventions (cohérence des réponses)")
    parser.add_argument(
        "--reel", action="store_true", help="avec le vrai modèle des échanges (payant)"
    )
    parser.add_argument("--cas", default="", help="seulement les cas dont le nom contient ce texte")
    parser.add_argument(
        "--mode",
        choices=("decision", "parole"),
        default="decision",
        help="decision : une décision JSON (défaut) ; parole : la parole et les actions (V2)",
    )
    parser.add_argument(
        "--rejeu",
        default="",
        help="mode parole : rejoue les réponses d'un banc réel (fichier JSON, sans appel)",
    )
    args = parser.parse_args(argv)
    if args.rejeu:
        replay = json.loads(Path(args.rejeu).read_text(encoding="utf-8"))["cas"]
        results = asyncio.run(run_parole(only=args.cas, replay=replay))
        return 1 if any(bad for _, bad, _ in results) else 0
    play_all = run_parole if args.mode == "parole" else run
    results = asyncio.run(play_all(real=args.reel, only=args.cas))
    return 1 if any(bad for _, bad, _ in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
