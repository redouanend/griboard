"""AG1: the agent's tools: their JSON schemas (bounded: lengths, enums, counts) given to the
model, and the strict reading of their arguments (`parse`). An argument outside the schema is
ignored; a value out of bounds is clipped (texts) or refused (enums, numbers): a refused call
is answered « impossible : … » and does nothing. Never any code or expression run."""

from dataclasses import dataclass
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, ValidationError

from app.generation.actions import COLORS
from app.providers.llm import ToolCall, ToolSpec
from app.safety.content import CATEGORIES


def _clip(limit: int):
    """A text kept to `limit` characters, single spaces (never refused for its length)."""

    def clip(value: Any) -> Any:
        if not isinstance(value, str):
            return value
        return " ".join(value.split())[:limit]

    return BeforeValidator(clip)


def _clip_list(limit: int, count: int):
    def clip(value: Any) -> Any:
        if not isinstance(value, list):
            return value
        out = [" ".join(v.split())[:limit] for v in value if isinstance(v, str) and v.strip()]
        return out[:count]

    return BeforeValidator(clip)


class _Args(BaseModel):
    model_config = ConfigDict(extra="ignore")  # an argument outside the schema: ignored


class Ecrire(_Args):
    quoi: Annotated[str, _clip(300), Field(min_length=1)]
    genre: Literal["explication", "exemple", "calcul", "schema"] = "explication"
    ou: Literal["ici", "nouvelle_zone", "page_a_part"] = "ici"


class Effacer(_Args):
    cible: Annotated[str, _clip(60)] = ""
    tout: bool = False


class Surligner(_Args):
    cible: Annotated[str, _clip(60), Field(min_length=1)]
    couleur: Literal[COLORS] | None = None  # type: ignore[valid-type]


class ProgrammeAller(_Args):
    etape: int = Field(ge=1, le=30)


class ProgrammeRefaire(_Args):
    titre: Annotated[str, _clip(80)] = ""
    etapes: Annotated[list[str], _clip_list(80, 8), Field(min_length=2, max_length=8)]
    garder_tableau: bool = True


class AttendreEleve(_Args):
    question: Annotated[str, _clip(200), Field(min_length=1)]
    reponses_rapides: Annotated[list[str], _clip_list(30, 3)] = Field(default_factory=list)


class Reprendre(_Args):
    ou: Literal["etape_en_cours", "debut_etape", "etape_suivante"] = "etape_en_cours"


class Pause(_Args):
    pass


class Vitesse(_Args):
    valeur: Literal["plus_lent", "normal", "plus_vite"]


class Refuser(_Args):
    categorie: Literal[CATEGORIES] = "danger"  # type: ignore[valid-type]


@dataclass(frozen=True)
class Tool:
    name: str
    description: str
    args: type[_Args]
    schema: dict


def _text(limit: int, what: str) -> dict:
    return {"type": "string", "maxLength": limit, "description": what}


TOOLS: tuple[Tool, ...] = (
    Tool(
        "ecrire",
        "Écrire ou dessiner au tableau, tout de suite (l'étape en cours s'arrête là où tu en "
        "es) : tu dis QUOI en mots, le rédacteur du tableau l'écrit. Ce que tu dis avant "
        "annonce ce que tu écris.",
        Ecrire,
        {
            "type": "object",
            "properties": {
                "quoi": _text(300, "ce qu'il faut écrire ou dessiner, en mots"),
                "genre": {"type": "string", "enum": ["explication", "exemple", "calcul", "schema"]},
                "ou": {"type": "string", "enum": ["ici", "nouvelle_zone", "page_a_part"]},
            },
            "required": ["quoi"],
        },
    ),
    Tool(
        "effacer",
        "Effacer un élément du tableau (`cible` : un id de <tableau>) ou tout ce qui est "
        "visible (`tout` : vrai ; le programme reste).",
        Effacer,
        {
            "type": "object",
            "properties": {
                "cible": _text(60, "un id de <tableau>"),
                "tout": {"type": "boolean"},
            },
        },
    ),
    Tool(
        "surligner",
        "Surligner un élément du tableau (`cible` : un id de <tableau>), ou changer sa couleur.",
        Surligner,
        {
            "type": "object",
            "properties": {
                "cible": _text(60, "un id de <tableau>"),
                "couleur": {"type": "string", "enum": list(COLORS)},
            },
            "required": ["cible"],
        },
    ),
    Tool(
        "programme_aller",
        "Aller à l'étape N du programme (numéro du tableau). Déjà jouée : rejouée depuis son "
        "début ; à venir : les étapes d'avant sont sautées. L'étape en cours s'arrête tout de "
        "suite.",
        ProgrammeAller,
        {
            "type": "object",
            "properties": {"etape": {"type": "integer", "minimum": 1, "maximum": 30}},
            "required": ["etape"],
        },
    ),
    Tool(
        "programme_refaire",
        "Remplacer la suite du programme (l'élève veut autre chose : une autre notion, un "
        "autre ordre). `titre` : la nouvelle notion (vide : la même) ; `etapes` : 2 à 8 titres "
        "courts. L'étape en cours s'arrête tout de suite, la 1re étape nouvelle suit.",
        ProgrammeRefaire,
        {
            "type": "object",
            "properties": {
                "titre": _text(80, "la nouvelle notion, vide si c'est la même"),
                "etapes": {
                    "type": "array",
                    "items": _text(80, "titre d'une étape"),
                    "minItems": 2,
                    "maxItems": 8,
                },
                "garder_tableau": {"type": "boolean"},
            },
            "required": ["etapes"],
        },
    ),
    Tool(
        "attendre_eleve",
        "Poser une question à l'élève et attendre sa réponse (la leçon s'arrête). "
        "`reponses_rapides` : 0 à 3 réponses courtes proposées en boutons.",
        AttendreEleve,
        {
            "type": "object",
            "properties": {
                "question": _text(200, "la question posée"),
                "reponses_rapides": {
                    "type": "array",
                    "items": _text(30, "une réponse courte"),
                    "maxItems": 3,
                },
            },
            "required": ["question"],
        },
    ),
    Tool(
        "reprendre",
        "Reprendre le programme après une parenthèse : là où on en était (`etape_en_cours`), "
        "au début de l'étape (`debut_etape`) ou à l'étape suivante (`etape_suivante`).",
        Reprendre,
        {
            "type": "object",
            "properties": {
                "ou": {
                    "type": "string",
                    "enum": ["etape_en_cours", "debut_etape", "etape_suivante"],
                }
            },
        },
    ),
    Tool(
        "pause",
        "Mettre la leçon en pause (l'élève l'a demandé) : rien ne repart sans lui.",
        Pause,
        {"type": "object", "properties": {}},
    ),
    Tool(
        "vitesse",
        "Changer la vitesse de la voix et de l'écriture.",
        Vitesse,
        {
            "type": "object",
            "properties": {
                "valeur": {"type": "string", "enum": ["plus_lent", "normal", "plus_vite"]}
            },
            "required": ["valeur"],
        },
    ),
    Tool(
        "refuser",
        "Refuser une demande interdite (voir les contenus interdits) ; dis-le en une phrase.",
        Refuser,
        {
            "type": "object",
            "properties": {"categorie": {"type": "string", "enum": list(CATEGORIES)}},
        },
    ),
)

BY_NAME = {t.name: t for t in TOOLS}
MAX_CALLS = 8  # tool calls carried out per turn; the next ones are refused


def specs() -> tuple[ToolSpec, ...]:
    """The tools as the adapter sends them to the model."""
    return tuple(ToolSpec(t.name, t.description, t.schema) for t in TOOLS)


@dataclass(frozen=True)
class Parsed:
    name: str
    args: _Args | None  # None: refused (`why`)
    why: str = ""


def parse(call: ToolCall) -> Parsed:
    """The call read against its schema: its arguments (extra ones dropped) or why not."""
    tool = BY_NAME.get(call.name)
    if tool is None:
        return Parsed(call.name[:40], None, "outil inconnu")
    try:
        return Parsed(tool.name, tool.args.model_validate(call.args))
    except ValidationError as err:
        fields = sorted({str(e["loc"][0]) for e in err.errors() if e.get("loc")})
        return Parsed(tool.name, None, "arguments invalides : " + ", ".join(fields or ["?"]))
