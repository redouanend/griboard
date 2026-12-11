"""Problems and fixes reported by the validator (compact format for the model, S08)."""

from dataclasses import asdict, dataclass

TYPES = (
    "schema",  # structure and context (S02)
    "duplicate",  # T4: the same content written twice on the board (an aside, then the column)
    "axes",  # T4: a graph without ticks and without any axis name
    "expr",  # an expression fails at some moment
    "out_of_board",
    "reserved",
    "overlap",
    "zone_overflow",
    "mark",  # a felt-pen mark (circle, underline, mark, box, tick) leaves its figure or column
    "contrast",  # a color is too light on the light board
    "tex",  # a formula outside the LaTeX whitelist, or malformed
    "calc",  # a number written in a text is not the computed value
    "answer",  # an expected answer is inconsistent
    "length",  # au fil (S08o): a plan or a step too short
    "annex",  # S13k2: a mini-step (annex page) aims at an element of the notebook
    "question",  # R7: a step of « Je participe » without its short question, or a genre repeated
    "given",  # P3: the answer of the question written or said earlier in its step
    "claim",  # P3: « f augmente » where the function of the figure does not
    "said",  # P3: an instruction read aloud (« je ne trace aucune droite »)
    "circuit",  # D1: a dipole not joined to the wire by both terminals, a misplaced arrow
)


@dataclass(frozen=True)
class Problem:
    type: str  # one of TYPES
    step: str  # step id
    beat: str  # "beats[i]", "question", "solution[i]" ("" for the step as a whole)
    ids: tuple[str, ...]
    msg: str
    suggest: str = ""

    @property
    def key(self) -> tuple:
        return (self.type, self.ids)

    def to_dict(self) -> dict:
        out = asdict(self)
        out["ids"] = list(self.ids)
        return {k: v for k, v in out.items() if v not in ("", [])}

    def __str__(self) -> str:
        where = f"{self.step}.{self.beat}" if self.beat else self.step
        tail = f" -> {self.suggest}" if self.suggest else ""
        return f"{self.type} {where} [{', '.join(self.ids)}]: {self.msg}{tail}"


@dataclass(frozen=True)
class Fix:
    step: str
    id: str
    msg: str

    def to_dict(self) -> dict:
        return asdict(self)

    def __str__(self) -> str:
        return f"fixed {self.step} [{self.id}]: {self.msg}"
