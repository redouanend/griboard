"""LaTeX formulas: whitelist check and box estimate.

`tex_errors(tex)` checks a formula (a `math.tex`, or the inside of a `$...$` in a text)
against a whitelist of common commands and environments: balanced braces, `\\left` /
`\\right` and `\\begin` / `\\end` pairs, arguments present, no `$`, no forbidden or unknown
command. MathJax renders it later in the browser; anything outside the list is refused.

`tex_extent(tex, display)` estimates the box MathJax draws, in em, with a small TeX-like
box model: TeX font metrics (widths, heights and depths of the characters), styles
(display, text, script, scriptscript), fractions, scripts and limits, radicals, sized
delimiters, big operators, accents and matrix-like environments. It is calibrated against
true MathJax boxes (web/scripts/measure-math.mjs -> api/tests/fixtures/math_boxes.json):
never smaller, at most 40 % larger.

The height also covers the ink MathJax draws outside its own box (S05): an enlarged vertical
bar (`|`, `\\|` with `\\big` ... `\\Bigg`, or stretched by `\\left` / `\\right`) is drawn
1.5 times as tall as its box, centred on it (measured in the browser). `tex_extent(...,
ink=False)` gives the box alone (the calibrated part).
"""

import re
from dataclasses import dataclass, field
from functools import lru_cache

from .handmath import char_box

TEX_MARGIN = 1.1  # estimates are widened by 10 % (width and height)
_TOKEN = r"\\[A-Za-z]+|\\.|[{}^_&]|\s+|."

# --- Font metrics (em): width, height, depth -------------------------------------------------

_IT_LOWER = dict(zip("abcdefghijklmnopqrstuvwxyz", (
    0.569, 0.579, 0.472, 0.587, 0.517, 0.552, 0.58, 0.581, 0.319, 0.319, 0.545, 0.288, 0.848,
    0.58, 0.578, 0.579, 0.576, 0.409, 0.491, 0.355, 0.576, 0.514, 0.728, 0.543, 0.544,
    0.476), strict=True))  # fmt: skip
_IT_UPPER = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (
    0.567, 0.602, 0.579, 0.639, 0.529, 0.521, 0.625, 0.674, 0.292, 0.3, 0.626, 0.492, 0.772,
    0.677, 0.686, 0.576, 0.683, 0.599, 0.539, 0.562, 0.656, 0.604, 0.855, 0.567, 0.6,
    0.532), strict=True))  # fmt: skip
_RM_LOWER = dict(zip("abcdefghijklmnopqrstuvwxyz", (
    0.544, 0.594, 0.478, 0.598, 0.545, 0.395, 0.52, 0.586, 0.282, 0.28, 0.512, 0.293, 0.857,
    0.586, 0.584, 0.594, 0.598, 0.386, 0.467, 0.361, 0.582, 0.492, 0.717, 0.485, 0.492,
    0.437), strict=True))  # fmt: skip
_RM_UPPER = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", (
    0.573, 0.608, 0.56, 0.644, 0.535, 0.491, 0.631, 0.68, 0.295, 0.305, 0.589, 0.498, 0.778,
    0.683, 0.692, 0.581, 0.691, 0.605, 0.545, 0.517, 0.662, 0.556, 0.826, 0.54, 0.55,
    0.522), strict=True))  # fmt: skip

_ASCENDERS = set("bdfhklt")
_DESCENDERS = set("gjpqy")

# name -> (width, height, depth); all ordinary symbols
_GREEK = {
    "alpha": (0.593, 0.539, 0.013), "beta": (0.599, 0.75, 0.216),
    "gamma": (0.503, 0.538, 0.216), "delta": (0.574, 0.75, 0.012),
    "epsilon": (0.476, 0.539, 0.012), "varepsilon": (0.483, 0.539, 0.012),
    "zeta": (0.477, 0.739, 0.216), "eta": (0.586, 0.539, 0.216), "theta": (0.573, 0.75, 0.012),
    "vartheta": (0.553, 0.75, 0.012), "iota": (0.271, 0.527, 0.011),
    "kappa": (0.537, 0.539, 0.011), "lambda": (0.489, 0.752, 0.012),
    "mu": (0.582, 0.527, 0.213), "nu": (0.503, 0.538, 0), "xi": (0.501, 0.75, 0.216),
    "pi": (0.6, 0.527, 0.011), "varpi": (0.726, 0.527, 0.012), "rho": (0.577, 0.539, 0.216),
    "varrho": (0.576, 0.539, 0.214), "sigma": (0.589, 0.533, 0.012),
    "varsigma": (0.475, 0.539, 0.216), "tau": (0.48, 0.527, 0.011),
    "upsilon": (0.564, 0.527, 0.012), "phi": (0.621, 0.748, 0.213),
    "varphi": (0.726, 0.539, 0.216), "chi": (0.47, 0.538, 0.211), "psi": (0.757, 0.527, 0.216),
    "omega": (0.77, 0.527, 0.012), "Gamma": (0.508, 0.689, 0), "Delta": (0.583, 0.689, 0),
    "Theta": (0.692, 0.701, 0.012), "Lambda": (0.573, 0.689, 0), "Xi": (0.511, 0.689, 0),
    "Pi": (0.675, 0.689, 0), "Sigma": (0.503, 0.689, 0), "Upsilon": (0.55, 0.689, 0),
    "Phi": (0.81, 0.689, 0), "Psi": (0.694, 0.689, 0), "Omega": (0.692, 0.701, 0),
}  # fmt: skip
_ORD = {
    "infty": (0.895, 0.487, 0), "partial": (0.504, 0.7, 0.012), "nabla": (0.611, 0.689, 0),
    "ell": (0.454, 0.75, 0.012), "hbar": (0.581, 0.748, 0), "emptyset": (0.9, 0.716, 0.016),
    "varnothing": (0.9, 0.716, 0.016), "forall": (0.552, 0.706, 0), "exists": (0.577, 0.69, 0),
    "angle": (0.692, 0.547, 0), "triangle": (0.6, 0.75, 0.2), "circ": (0.3, 0.37, 0),
    "prime": (0.375, 0.463, 0), "ldots": (0.738, 0.127, 0.012), "cdots": (0.738, 0.349, 0),
    "dots": (0.738, 0.127, 0.012), "vdots": (0.6, 0.85, 0.25), "ddots": (0.6, 0.85, 0.25),
    "neg": (0.5, 0.361, 0), "%": (0.826, 0.711, 0.031), "$": (0.531, 0.824, 0.155),
    "&": (0.729, 0.701, 0.012), "#": (0.518, 0.669, 0), "_": (0.52, -0.063, 0.142),
    "{": (0.322, 0.736, 0.236), "}": (0.322, 0.736, 0.236), "lbrace": (0.322, 0.736, 0.236),
    "rbrace": (0.322, 0.736, 0.236), "|": (0.577, 0.716, 0.216), "Vert": (0.577, 0.716, 0.216),
    "vert": (0.403, 0.746, 0.186), "backslash": (0.52, 0.737, 0.174),
    "langle": (0.336, 0.73, 0.23), "rangle": (0.336, 0.73, 0.23),
    "lfloor": (0.322, 0.716, 0.216), "rfloor": (0.322, 0.716, 0.216),
    "lceil": (0.322, 0.716, 0.216), "rceil": (0.322, 0.716, 0.216),
    "checkmark": (0.6, 0.75, 0.2), "degree": (0.4, 0.715, 0), "top": (0.6, 0.75, 0.2),
}  # fmt: skip
_BIN = {
    "pm": (0.5, 0.538, 0), "mp": (0.5, 0.538, 0), "times": (0.5, 0.46, 0),
    "cdot": (0.26, 0.35, 0), "div": (0.5, 0.532, 0), "ast": (0.511, 0.47, 0),
    "star": (0.6, 0.75, 0.2), "bullet": (0.26, 0.35, 0), "cup": (0.576, 0.546, 0),
    "cap": (0.576, 0.546, 0), "setminus": (0.6, 0.75, 0.2), "wedge": (0.592, 0.546, 0),
    "land": (0.592, 0.546, 0), "vee": (0.592, 0.546, 0), "lor": (0.592, 0.546, 0),
    "oplus": (0.6, 0.535, 0), "otimes": (0.6, 0.535, 0), "odot": (0.6, 0.535, 0),
    "intercal": (0.5, 0.45, 0.2),
}  # fmt: skip
_REL = {
    "leq": (0.5, 0.581, 0), "le": (0.5, 0.581, 0), "geq": (0.5, 0.581, 0),
    "ge": (0.5, 0.581, 0), "neq": (0.5, 0.546, 0), "ne": (0.5, 0.546, 0),
    "approx": (0.5, 0.446, 0), "equiv": (0.5, 0.494, 0), "sim": (0.5, 0.35, 0),
    "simeq": (0.5, 0.446, 0), "cong": (0.5, 0.542, 0), "propto": (0.698, 0.487, 0),
    "to": (1.04, 0.492, 0), "rightarrow": (1.04, 0.492, 0), "leftarrow": (1.04, 0.492, 0),
    "Rightarrow": (1.04, 0.548, 0), "Leftarrow": (1.04, 0.548, 0),
    "Leftrightarrow": (1.12, 0.548, 0), "leftrightarrow": (1.12, 0.492, 0),
    "longrightarrow": (1.64, 0.492, 0), "longleftarrow": (1.64, 0.492, 0),
    "Longrightarrow": (1.64, 0.548, 0), "Longleftrightarrow": (1.76, 0.548, 0),
    "iff": (2.316, 0.548, 0), "implies": (2.196, 0.548, 0), "mapsto": (1.04, 0.492, 0),
    "in": (0.656, 0.536, 0), "notin": (0.656, 0.642, 0.082), "ni": (0.656, 0.536, 0),
    "subset": (0.652, 0.536, 0), "subseteq": (0.652, 0.618, 0.058), "supset": (0.652, 0.536, 0),
    "supseteq": (0.652, 0.618, 0.058), "perp": (0.719, 0.62, 0),
    "parallel": (0.617, 0.746, 0.186), "mid": (0.403, 0.746, 0.186), "ll": (0.8, 0.498, 0),
    "gg": (0.8, 0.498, 0), "leqslant": (0.5, 0.581, 0.015), "geqslant": (0.5, 0.581, 0.015),
    "triangleq": (0.778, 0.86, 0), "longleftrightarrow": (1.8, 0.492, 0),
    # Q5 (point 7): the equilibrium of chemistry (MathJax draws it)
    "rightleftharpoons": (1.0, 0.716, 0.083), "leftrightharpoons": (1.0, 0.716, 0.083),
    "rightharpoonup": (1.0, 0.511, 0), "leftharpoonup": (1.0, 0.511, 0),
}  # fmt: skip
# big operators: text (w, h, d), display (w, h, d), limits above/below in display style
_BIG = {
    "sum": ((0.685, 0.681, 0.181), (1.28, 1.014, 0.514), True),
    "prod": ((0.736, 0.681, 0.181), (1.403, 1.014, 0.514), True),
    "coprod": ((0.736, 0.681, 0.181), (1.403, 1.014, 0.514), True),
    "bigcup": ((0.6, 0.725, 0.225), (0.6, 0.725, 0.225), True),
    "bigcap": ((0.6, 0.725, 0.225), (0.6, 0.725, 0.225), True),
    "int": ((0.701, 0.775, 0.275), (1.18, 1.287, 0.787), False),
    "oint": ((0.701, 0.775, 0.275), (1.18, 1.287, 0.787), False),
    "iint": ((0.981, 0.775, 0.275), (1.64, 1.287, 0.787), False),
    "iiint": ((1.261, 0.775, 0.275), (2.1, 1.287, 0.787), False),
}
_NAMED_OPS = frozenset({
    "sin", "cos", "tan", "cot", "sec", "csc", "arcsin", "arccos", "arctan", "sinh", "cosh",
    "tanh", "coth", "ln", "log", "lg", "exp", "arg", "deg", "dim", "ker", "hom",
})  # fmt: skip
_LIMIT_OPS = frozenset({"lim", "max", "min", "sup", "inf", "det", "gcd", "Pr", "limsup",
                        "liminf"})  # fmt: skip
_SPACES = {",": .167, ":": .222, ">": .222, ";": .278, "!": -.167, " ": .25, "quad": 1.0,
           "qquad": 2.0, "enspace": .5, "thinspace": .167}  # fmt: skip
_ACCENTS = {"hat": .25, "widehat": .3, "tilde": .25, "widetilde": .3, "bar": .2, "dot": .2,
            "ddot": .2, "check": .25, "breve": .25, "acute": .25, "grave": .25, "vec": .5,
            "mathring": .25, "overline": .4, "overrightarrow": .4, "overleftarrow": .4,
            "overbrace": .6}  # fmt: skip
_UNDER = {"underline": 0.2, "underbrace": 0.6, "underrightarrow": 0.4}
_ROMAN = frozenset(
    {
        "text",
        "textrm",
        "textup",
        "textnormal",
        "mbox",
        "mathrm",
        "textbf",
        "mathbf",
        "mathsf",
        "textsf",
        "mathtt",
        "texttt",
        "operatorname",
    }
)
_ITALIC = frozenset({"mathit", "textit", "emph"})
_CALLIGRAPHIC = frozenset({"mathcal", "mathbb", "mathfrak", "mathscr"})
_STYLES = {"displaystyle": 0, "textstyle": 1, "scriptstyle": 2, "scriptscriptstyle": 3}
_FRACS = frozenset({"frac", "dfrac", "tfrac", "cfrac", "binom", "dbinom", "tbinom"})
_STACKS = frozenset({"overset", "underset", "stackrel"})
_BIG_DELIMS = {"big": 1.32, "Big": 1.648, "bigg": 2.304, "Bigg": 2.632}
_BIG_DELIMS.update({f"{k}{s}": v for k, v in list(_BIG_DELIMS.items()) for s in "lrm"})

# delimiters (MathJax-Fira): widths at the sizes 1.0 (normal), 1.32, 1.648, 1.976, 2.304,
# 2.632 em (then extensible); big, Big, bigg, Bigg are the 2nd, 3rd, 5th and 6th sizes
_DELIM_SIZES = (1.0, 1.32, 1.648, 1.976, 2.304, 2.632)
_PAREN = (0.324, 0.342, 0.36, 0.379, 0.397, 0.415)
_BRACKET = (0.322, 0.335, 0.348, 0.362, 0.375, 0.388)
_BRACE = (0.322, 0.345, 0.368, 0.391, 0.414, 0.438)
_BAR = (0.403, 0.409, 0.416, 0.423, 0.43, 0.437)
_DBAR = (0.577, 0.589, 0.602, 0.615, 0.627, 0.64)
_ANGLE = (0.336, 0.365, 0.389, 0.413, 0.436, 0.46)
_FLOOR = (0.322, 0.335, 0.348, 0.362, 0.375, 0.388)
DELIMITERS = {
    "(": _PAREN, ")": _PAREN, "[": _BRACKET, "]": _BRACKET, "\\{": _BRACE, "\\}": _BRACE,
    "\\lbrace": _BRACE, "\\rbrace": _BRACE, "|": _BAR, "\\vert": _BAR, "\\lvert": _BAR,
    "\\rvert": _BAR, "\\|": _DBAR, "\\Vert": _DBAR, "\\lVert": _DBAR, "\\rVert": _DBAR,
    "\\langle": _ANGLE, "\\rangle": _ANGLE, "\\lfloor": _FLOOR, "\\rfloor": _FLOOR,
    "\\lceil": _FLOOR, "\\rceil": _FLOOR, "/": _BRACKET, ".": (0, 0, 0, 0, 0, 0),
}  # fmt: skip

# vertical bars: with the TeX font MathJax drew an enlarged bar 1.5 times as tall as its box;
# with MathJax-Fira the ink of every delimiter is its box (measured on the SVG paths, S07c)
_BARS = frozenset({"|", "\\vert", "\\lvert", "\\rvert", "\\|", "\\Vert", "\\lVert", "\\rVert"})
_BAR_INK = 1.0

# environments: (cell style offset, column gap in em, left delimiter, right delimiter)
ENVIRONMENTS = {
    "matrix": (1, 1.0, None, None), "pmatrix": (1, 1.0, "(", ")"),
    "bmatrix": (1, 1.0, "[", "]"), "Bmatrix": (1, 1.0, "\\{", "\\}"),
    "vmatrix": (1, 1.0, "|", "|"), "Vmatrix": (1, 1.0, "\\|", "\\|"),
    "smallmatrix": (2, .333, None, None), "cases": (1, 1.0, "\\{", None),
    "aligned": (0, 2.0, None, None), "gathered": (0, 1.0, None, None),
    "split": (0, 2.0, None, None),
}  # fmt: skip

# --- Whitelist ---------------------------------------------------------------------------------

_ONE_ARG = (
    _ROMAN
    | _ITALIC
    | _CALLIGRAPHIC
    | set(_ACCENTS)
    | set(_UNDER)
    | {"sqrt", "boldsymbol", "bm", "pmb", "phantom", "hphantom", "vphantom"}
)
_TWO_ARGS = _FRACS | _STACKS
ARG_COUNT = {**{c: 1 for c in _ONE_ARG}, **{c: 2 for c in _TWO_ARGS}}
ALLOWED = frozenset(
    set(_GREEK) | set(_ORD) | set(_BIN) | set(_REL) | set(_BIG) | _NAMED_OPS | _LIMIT_OPS
    | {k for k in _SPACES if k.isalpha()} | set(ARG_COUNT) | set(_STYLES) | set(_BIG_DELIMS)
    | {"left", "right", "middle", "begin", "end", "limits", "nolimits", "lvert", "rvert",
       "lVert", "rVert", "bmod", "pmod", "not"}
)  # fmt: skip
FORBIDDEN = frozenset({
    "def", "gdef", "edef", "xdef", "let", "newcommand", "renewcommand", "providecommand",
    "newenvironment", "renewenvironment", "DeclareMathOperator", "input", "include", "require",
    "href", "url", "html", "class", "cssId", "style", "data", "unicode", "mmlToken", "toggle",
    "catcode", "csname", "endcsname", "expandafter", "futurelet", "write", "read", "openin",
    "openout", "immediate", "special", "begingroup", "endgroup", "mathchoice", "char", "verb",
    "color", "colorbox", "textcolor", "bbox", "raise", "lower", "loop", "tag", "label", "ref",
    "eqref", "includegraphics", "lowercase", "uppercase", "string", "noexpand", "relax",
})  # fmt: skip
_ESCAPES = frozenset(",:;! >{}|%$&#_\\")


def _tokens(tex: str) -> list[str]:
    return re.findall(_TOKEN, tex, re.S)


def _group_name(toks: list[str], i: int) -> tuple[str | None, int]:
    """Name inside {...} starting at toks[i] (for \\begin / \\end)."""
    j = i
    while j < len(toks) and toks[j].isspace():
        j += 1
    if j >= len(toks) or toks[j] != "{":
        return None, j
    name, j = [], j + 1
    while j < len(toks) and toks[j] != "}":
        name.append(toks[j])
        j += 1
    return "".join(name).strip(), j + 1


@lru_cache(maxsize=4096)
def tex_errors(tex: str) -> tuple[str, ...]:
    """Problems of a formula for the whitelist (empty: accepted)."""
    errors: list[str] = []
    toks = _tokens(tex)
    stack: list[str] = []  # "{", "left", "env:<name>"
    i = 0

    def has_arg(j: int) -> bool:
        while j < len(toks) and toks[j].isspace():
            j += 1
        return j < len(toks) and toks[j] not in ("}", "&", "\\\\", "^", "_")

    while i < len(toks):
        tok = toks[i]
        i += 1
        if tok == "$":
            errors.append("'$' is not allowed inside a formula")
        elif tok == "{":
            stack.append("{")
        elif tok == "}":
            if not stack or stack[-1] != "{":
                errors.append("unbalanced braces: '}' without '{'")
            else:
                stack.pop()
        elif tok in ("^", "_"):
            if not has_arg(i):
                errors.append(f"missing argument after '{tok}'")
            elif i < len(toks) - 1:
                j = i
                while j < len(toks) and toks[j].isspace():
                    j += 1
                depth, j = (1, j + 1) if toks[j] == "{" else (0, j + 1)
                while depth and j < len(toks):
                    depth += (toks[j] == "{") - (toks[j] == "}")
                    j += 1
                while j < len(toks) and toks[j].isspace():
                    j += 1
                if j < len(toks) and toks[j] == tok:
                    errors.append(f"double {'superscript' if tok == '^' else 'subscript'}")
        elif tok in ("&", "\\\\"):
            if not any(s.startswith("env:") for s in stack):
                what = "'&'" if tok == "&" else "'\\\\' (line break)"
                errors.append(f"{what} is only allowed inside an environment (aligned, cases...)")
        elif tok.startswith("\\") and len(tok) == 2 and not tok[1].isalpha():
            if tok[1] not in _ESCAPES:
                errors.append(f"unknown command {tok!r}")
        elif tok.startswith("\\"):
            name = tok[1:]
            if name in FORBIDDEN:
                errors.append(f"forbidden command \\{name}")
            elif name not in ALLOWED:
                errors.append(f"unknown command \\{name}")
            elif name in ("begin", "end"):
                env, i = _group_name(toks, i)
                if env not in ENVIRONMENTS:
                    errors.append(
                        f"unknown environment {env!r}" if env else f"\\{name} needs {{name}}"
                    )
                elif name == "begin":
                    stack.append(f"env:{env}")
                elif not stack or stack[-1] != f"env:{env}":
                    errors.append(f"\\end{{{env}}} without \\begin{{{env}}}")
                else:
                    stack.pop()
            elif name in ("left", "right", "middle") or name in _BIG_DELIMS:
                j = i
                while j < len(toks) and toks[j].isspace():
                    j += 1
                if j >= len(toks) or toks[j] not in DELIMITERS:
                    errors.append(f"\\{name} needs a delimiter such as ( [ | \\{{ or .")
                else:
                    i = j + 1
                if name == "left":
                    stack.append("left")
                elif name == "right":
                    if not stack or stack[-1] != "left":
                        errors.append("\\right without \\left")
                    else:
                        stack.pop()
                elif name == "middle" and "left" not in stack:
                    errors.append("\\middle outside \\left ... \\right")
            elif name in ARG_COUNT:
                j = i
                if name == "sqrt":
                    while j < len(toks) and toks[j].isspace():
                        j += 1
                    if j < len(toks) and toks[j] == "[":
                        while j < len(toks) and toks[j] != "]":
                            j += 1
                        j += 1
                for _ in range(ARG_COUNT[name]):
                    if not has_arg(j):
                        errors.append(f"missing argument for \\{name}")
                        break
                    while toks[j].isspace():
                        j += 1
                    if toks[j] == "{":
                        depth, j = 1, j + 1
                        while depth and j < len(toks):
                            depth += (toks[j] == "{") - (toks[j] == "}")
                            j += 1
                    else:
                        j += 1
                if name in _ROMAN | _ITALIC and name.startswith(("text", "mbox", "emph")):
                    i = j  # text arguments are not parsed as math
    for s in reversed(stack):
        if s == "{":
            errors.append("unbalanced braces: missing '}'")
        elif s == "left":
            errors.append("\\left without \\right")
        else:
            errors.append(f"\\begin{{{s[4:]}}} without \\end{{{s[4:]}}}")
    return tuple(dict.fromkeys(errors))


def inline_formulas(text: str) -> tuple[list[str], list[str]]:
    """The $...$ formulas of a text, and problems with the $ signs themselves."""
    parts = text.split("$")
    errors = ["unbalanced '$' (an inline formula is written $...$)"] if len(parts) % 2 == 0 else []
    formulas = parts[1::2] if not errors else parts[1:-1:2]
    errors += ["empty formula '$$'" for f in formulas if not f.strip()]
    return [f for f in formulas if f.strip()], errors


# --- Box estimate ------------------------------------------------------------------------------

_K = (1.0, 1.0, 0.707, 0.5)  # size of the display, text, script and scriptscript styles


@dataclass
class _Atom:
    w: float
    asc: float
    desc: float
    kind: str = "ord"  # ord, bin, rel, op, open, close, punct
    char: bool = False  # a single character (scripts placed by TeX's char rules)
    limits: bool = False  # display-style limits above and below


@dataclass
class _Row:
    atoms: list[_Atom] = field(default_factory=list)
    style: int = 0

    def box(self) -> _Atom:
        atoms = self.atoms
        k = _K[self.style]
        kinds = [a.kind for a in atoms]
        for n, kind in enumerate(kinds):  # a binary operator at the start is ordinary
            if kind == "bin":
                before = kinds[n - 1] if n else None
                after = kinds[n + 1] if n + 1 < len(kinds) else None
                if before in (None, "bin", "rel", "open", "punct", "op") or after in (
                    None, "rel", "close", "punct"):  # fmt: skip
                    kinds[n] = "ord"
        w = sum(a.w for a in atoms)
        if self.style <= 1:
            for a, b in zip(kinds, kinds[1:], strict=False):
                if "bin" in (a, b):
                    w += 0.222 * k
                elif "rel" in (a, b) and a != b:
                    w += 0.278 * k
                elif a == "op" and b in ("ord", "op", "open"):
                    w += 0.167 * k
                elif a == "punct":
                    w += 0.167 * k
        asc = max([a.asc for a in atoms] or [0.0])
        desc = max([a.desc for a in atoms] or [0.0])
        return _Atom(w, asc, desc)


def _char_metrics(ch: str, roman: bool) -> tuple[float, float, float]:
    """(width, height, depth) of a character, the widest of MathJax-Fira and the handwriting
    fonts (S08i: formulas are written in the student's handwriting font, em)."""
    w, h, d = _fira_metrics(ch, roman)
    hand = char_box("−" if ch == "-" else ch)
    if hand is None:
        return w, h, d
    return max(w, hand[0]), max(h, hand[1]), max(d, hand[2])


def _fira_metrics(ch: str, roman: bool) -> tuple[float, float, float]:
    """(width, height, depth) of a character in MathJax-Fira (em)."""
    if ch.isdigit():
        return 0.56, 0.701, 0.022
    if ch in _IT_LOWER:
        w = _RM_LOWER[ch] if roman else _IT_LOWER[ch]
        h = 0.75 if ch in _ASCENDERS else (0.78 if ch in "ij" else 0.539)
        d = 0.216 if ch in _DESCENDERS or (ch == "f" and not roman) else 0.012
        return w, h, d
    if ch in _IT_UPPER:
        d = {"Q": 0.103, "J": 0.138}.get(ch, 0.012)
        return (_RM_UPPER[ch] if roman else _IT_UPPER[ch]), 0.701, d
    if ch == " ":
        return 0.333, 0, 0
    if ch in ",;":
        return 0.24, 0.495 if ch == ";" else 0.127, 0.166
    if ch in ".:":
        return 0.24, 0.495 if ch == ":" else 0.127, 0.012
    if ch in "()[]/|":
        w = 0.324 if ch in "()" else 0.322 if ch in "[]" else 0.403 if ch == "|" else 0.52
        return w, 0.746, 0.245
    if ch == "'":
        return 0.348, 0.69, 0
    if ch in "+-*":
        return 0.511, 0.47, 0
    if ch in "=<>":
        return 0.5, 0.498, 0
    if ch in "!?":
        return 0.459, 0.701, 0.012
    return 0.6, 0.75, 0.2  # accented letters, symbols, glyphs Fira lacks (fallback box)


class _Measure:
    def __init__(self, tex: str, ink: bool = False):
        self.toks = _tokens(tex)
        self.i = 0
        self.ink = ink  # heights of the ink drawn (enlarged bars) instead of the boxes

    def peek(self) -> str | None:
        while self.i < len(self.toks) and self.toks[self.i].isspace():
            self.i += 1
        return self.toks[self.i] if self.i < len(self.toks) else None

    def next(self) -> str | None:
        tok = self.peek()
        if tok is not None:
            self.i += 1
        return tok

    def raw_group(self) -> str:
        """Text of a {...} argument, spaces kept (for \\text)."""
        if self.peek() != "{":
            return self.next() or ""
        self.i += 1
        depth, out = 1, []
        while self.i < len(self.toks):
            tok = self.toks[self.i]
            self.i += 1
            depth += (tok == "{") - (tok == "}")
            if depth == 0:
                break
            out.append(tok)
        return "".join(out)

    def arg(self, style: int) -> _Atom:
        """One argument: {...} or a single token."""
        tok = self.next()
        if tok is None or tok == "}":
            return _Atom(0, 0, 0)
        if tok == "{":
            return self.seq(style, ("}",))[0].box()
        row = _Row(style=style)
        self.atom(tok, row)
        return row.box()

    def seq(self, style: int, stops: tuple[str, ...]) -> tuple[_Row, str | None]:
        row = _Row(style=style)
        while True:
            tok = self.next()
            if tok is None or tok in stops:
                return row, tok
            self.atom(tok, row)

    # -- atoms --

    def atom(self, tok: str, row: _Row) -> None:
        style, k = row.style, _K[row.style]
        if tok == "{":
            inner, _ = self.seq(style, ("}",))
            row.atoms.append(inner.box())
        elif tok in ("^", "_"):
            self.scripts(tok, row)
        elif tok == "'":
            base = row.atoms[-1] if row.atoms else _Atom(0, 0, 0)
            base.w += 0.3 * k
            base.asc = max(base.asc, 0.8 * k)
        elif tok == "~":
            row.atoms.append(_Atom(0.333 * k, 0, 0))
        elif tok.startswith("\\"):
            self.command(tok, row)
        else:
            w, h, d = _char_metrics(tok, roman=False)
            kind = ("bin" if tok in "+-*" else "rel" if tok in "=<>:" else "punct" if tok in ",;"
                    else "open" if tok in "([" else "close" if tok in ")]!" else "ord")  # fmt: skip
            row.atoms.append(_Atom(w * k, h * k, d * k, kind, char=True))

    def scripts(self, first: str, row: _Row) -> None:
        style, k = row.style, _K[row.style]
        small = 2 if style <= 1 else 3
        ks = _K[small]
        sup = sub = None
        tok = first
        while tok in ("^", "_"):
            box = self.arg(small)
            if tok == "^":
                sup = box
            else:
                sub = box
            tok = self.peek()
            if tok in ("^", "_") and (sup if tok == "^" else sub) is None:
                self.next()
            else:
                break
        base = row.atoms.pop() if row.atoms else _Atom(0, 0, 0)
        if base.limits and style == 0:
            w = max(base.w, sup.w if sup else 0, sub.w if sub else 0)
            asc = base.asc + (0.2 * k + sup.asc + sup.desc if sup else 0)
            desc = base.desc + (0.2 * k + sub.asc + sub.desc if sub else 0)
            row.atoms.append(_Atom(w, asc, desc, base.kind))
            return
        asc, desc = base.asc, base.desc
        if sup is not None:
            low = (0.413 if style == 0 else 0.363 if style == 1 else 0.289) * k
            u = max(low, sup.desc + 0.108 * k) if base.char else max(base.asc - 0.386 * ks, low)
            asc = max(asc, u + sup.asc)
        if sub is not None:
            v = (
                max(0.15 * k, sub.asc - 0.345 * k)
                if base.char
                else max(base.desc + 0.05 * ks, 0.15 * k)
            )
            if sup is not None:
                v = max(v, 0.247 * k)
            desc = max(desc, v + sub.desc)
        w = base.w + max(sup.w if sup else 0, sub.w if sub else 0) + 0.056 * k
        row.atoms.append(_Atom(w, asc, desc, base.kind))

    def delimiter(self, tok: str | None, need: float, k: float) -> tuple[float, float]:
        """(width, size) of a delimiter sized to cover `need` em around the math axis."""
        widths = DELIMITERS.get(tok or ".", _PAREN)
        for n, size in enumerate(_DELIM_SIZES):
            if size * k >= need * 0.901:
                return widths[n] * k, size * k
        return widths[-1] * k, need

    def fixed_delimiter(self, tok: str | None, size: float, k: float) -> _Atom:
        widths = DELIMITERS.get(tok or ".", _PAREN)
        n = _DELIM_SIZES.index(size)
        half = size / 2
        if self.ink and tok in _BARS:
            half *= _BAR_INK
        return _Atom(widths[n] * k, (0.25 + half) * k, (half - 0.25) * k)

    def wrap(self, inner: _Atom, left: str | None, right: str | None, k: float) -> _Atom:
        need = 2 * max(inner.asc - 0.25 * k, inner.desc + 0.25 * k)
        w, asc, desc = inner.w, inner.asc, inner.desc
        for d in (left, right):
            if d is None:
                continue
            dw, size = self.delimiter(d, need, k)
            w += dw
            if self.ink and d in _BARS and size > k:
                size *= _BAR_INK
            asc, desc = max(asc, 0.25 * k + size / 2), max(desc, size / 2 - 0.25 * k)
        return _Atom(w, asc, desc)

    def text(self, raw: str, k: float, roman: bool = True) -> _Atom:
        w, asc, desc = 0.0, 0.0, 0.0
        for ch in raw.replace("\\,", " ").replace("\\ ", " ").replace("{", "").replace("}", ""):
            cw, h, d = _char_metrics(ch, roman=roman)
            w, asc, desc = w + cw, max(asc, h), max(desc, d)
        return _Atom(w * k, asc * k, desc * k)

    def command(self, tok: str, row: _Row) -> None:
        name = tok[1:]
        style, k = row.style, _K[row.style]
        add = row.atoms.append
        if name in _SPACES:
            add(_Atom(_SPACES[name] * k, 0, 0))
        elif name in _GREEK or name in _ORD:
            w, h, d = _GREEK.get(name) or _ORD[name]
            add(_Atom(w * k, h * k, d * k, char=True))
        elif name in _BIN:
            w, h, d = _BIN[name]
            add(_Atom(w * k, h * k, d * k, "bin", char=True))
        elif name in _REL:
            w, h, d = _REL[name]
            add(_Atom(w * k, h * k, d * k, "rel", char=True))
        elif name == "\\":
            pass  # a line break outside an environment: refused by tex_errors
        elif name in _FRACS:
            self.frac(name, row)
        elif name == "sqrt":
            index = None
            if self.peek() == "[":
                self.next()
                index, _ = self.seq(3, ("]",))
            inner = self.arg(style)
            w = inner.w + 0.853 * k + (max(index.box().w - 0.3 * k, 0.1 * k) if index else 0)
            asc = max(inner.asc + 0.2 * k, 0.8 * k)
            desc = max(inner.desc + 0.15 * k, 0.25 * k)
            add(_Atom(w, asc, desc))
        elif name in _ROMAN:
            raw = self.raw_group()
            box = self.text(raw, k)
            if name in ("mathbf", "textbf"):
                box.w *= 1.1
            if name == "operatorname":
                box.kind = "op"
            add(box)
        elif name in _ITALIC:
            add(self.text(self.raw_group(), k, roman=False))
        elif name in _CALLIGRAPHIC:
            raw = self.raw_group()
            add(_Atom(0.85 * k * max(1, len(raw.strip())), 0.72 * k, 0.05 * k))
        elif name in ("boldsymbol", "bm", "pmb"):
            box = self.arg(style)
            box.w *= 1.1
            add(box)
        elif name in ("phantom", "hphantom", "vphantom"):
            box = self.arg(style)
            if name == "vphantom":
                box.w = 0
            add(box)
        elif name in _ACCENTS:
            box = self.arg(style)
            box.asc += _ACCENTS[name] * k
            if name.startswith("over") and name != "overline":
                box.w = max(box.w, 1.0 * k)
            add(box)
        elif name in _UNDER:
            box = self.arg(style)
            box.desc += _UNDER[name] * k
            add(box)
        elif name in _STACKS:
            top = self.arg(2 if style <= 1 else 3)
            base = self.arg(style)
            if name == "underset":
                add(_Atom(max(top.w, base.w), base.asc, base.desc + 0.15 * k + top.asc + top.desc))
            else:
                add(
                    _Atom(
                        max(top.w, base.w),
                        base.asc + 0.15 * k + top.asc + top.desc,
                        base.desc,
                        "rel" if name == "stackrel" else "ord",
                    )
                )
        elif name in _STYLES:
            rest, stop = self.seq(_STYLES[name], ("}", "&", "\\\\", "\\end", "\\right"))
            add(rest.box())
            if stop is not None:
                self.i -= 1  # let the caller see its stop token
        elif name in _BIG:
            text, disp, limits = _BIG[name]
            w, h, d = disp if style == 0 else text
            add(_Atom(w * k, h * k, d * k, "op", char=False, limits=limits and style == 0))
        elif name in _NAMED_OPS or name in _LIMIT_OPS:
            box = self.text(name, k)
            box.kind, box.limits = "op", name in _LIMIT_OPS and style == 0
            add(box)
        elif name in ("limits", "nolimits"):
            if row.atoms:
                row.atoms[-1].limits = name == "limits"
        elif name == "left":
            left = self.next()
            inner, _ = self.seq(style, ("\\right",))
            right = self.next()
            add(self.wrap(inner.box(), left, right, k))
        elif name == "middle":
            self.next()
            add(_Atom(0.333 * k, 0.75 * k, 0.25 * k))
        elif name in _BIG_DELIMS:
            atom = self.fixed_delimiter(self.next(), _BIG_DELIMS[name], k)
            atom.kind = "open" if name.endswith("l") else "close" if name.endswith("r") else "ord"
            add(atom)
        elif name == "begin":
            self.environment(row)
        elif name in ("bmod", "pmod"):
            add(self.text("mod", k))
            if name == "pmod":
                inner = self.arg(style)
                add(_Atom(inner.w + 1.5 * k, max(inner.asc, 0.75 * k), max(inner.desc, 0.25 * k)))
        elif name == "not":
            pass  # combines with the next relation
        elif len(name) == 1:
            w, h, d = _ORD.get(name, (0.5, 0.75, 0.25))
            add(_Atom(w * k, h * k, d * k, char=True))
        else:
            add(_Atom(1.0 * k, 0.75 * k, 0.25 * k))  # unknown: refused by tex_errors

    def frac(self, name: str, row: _Row) -> None:
        style = row.style
        if name in ("dfrac", "cfrac", "dbinom"):
            style = 0
        elif name in ("tfrac", "tbinom"):
            style = max(style, 1)
        k = _K[style]
        inner = {0: 1, 1: 2, 2: 3, 3: 3}[style]
        num, den = self.arg(inner), self.arg(inner)
        u, v = (0.677, 0.686) if style == 0 else (0.394, 0.345)
        u = max(u * k, num.desc + 0.4 * k)
        v = max(v * k, den.asc - 0.1 * k)
        box = _Atom(max(num.w, den.w) + 0.44 * k, u + num.asc, v + den.desc)
        if "binom" in name:
            box = self.wrap(box, "(", ")", k)
        row.atoms.append(box)

    def environment(self, row: _Row) -> None:
        name = self.raw_group().strip()
        offset, gap, left, right = ENVIRONMENTS.get(name, (1, 1.0, None, None))
        k = _K[row.style]
        cell_style = max(row.style, offset)
        rows: list[list[_Atom]] = [[]]
        while True:
            cell, stop = self.seq(cell_style, ("&", "\\\\", "\\end"))
            box = cell.box()
            col = len(rows[-1])
            if name in ("aligned", "split") and col % 2 == 1:
                box.w += 0.278 * k  # "&=": the relation keeps its space on the left
            rows[-1].append(box)
            if stop == "\\\\":
                rows.append([])
            elif stop != "&":
                if stop == "\\end":
                    self.raw_group()
                break
        rows = [r for r in rows if r and (len(r) > 1 or r[0].w > 0)] or [[_Atom(0, 0, 0)]]
        cols = max(len(r) for r in rows)
        widths = [max((r[c].w for r in rows if c < len(r)), default=0) for c in range(cols)]
        if name in ("aligned", "split"):
            gaps = sum(gap * k for c in range(1, cols) if c % 2 == 0)
        else:
            gaps = gap * k * (cols - 1)
        sep = (0.25 if name in ("aligned", "split", "gathered") else 0.2) * k
        heights = [max(.75 * k, *(c.asc for c in r)) + max(.25 * k, *(c.desc for c in r))
                   for r in rows]  # fmt: skip
        total = sum(heights) + sep * (len(rows) - 1)
        box = _Atom(sum(widths) + gaps, total / 2 + 0.25 * k, total / 2 - 0.25 * k)
        if left or right:
            box = self.wrap(box, left, right, k)
        row.atoms.append(box)


@lru_cache(maxsize=4096)
def tex_extent(tex: str, display: bool = True, ink: bool = True) -> tuple[float, float]:
    """Prudent (width, height) of a formula in em (one em = the font size); with `ink`, the
    height also covers what MathJax draws outside its box (enlarged bars)."""
    row, _ = _Measure(tex).seq(0 if display else 1, ())
    box = row.box()
    h = box.asc + box.desc
    if ink and ("|" in tex or "vert" in tex or "Vert" in tex):
        row, _ = _Measure(tex, ink=True).seq(0 if display else 1, ())
        drawn = row.box()
        h = max(h, drawn.asc + drawn.desc)
    return box.w * TEX_MARGIN, h * TEX_MARGIN
