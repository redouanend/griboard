"""S09b: LaTeX written by the reading model, made displayable before it is checked.

The white list (app/scenario/tex.py) accepts the common notations of higher education
(\\triangleq, \\longleftrightarrow, \\intercal...). A few commands the board (MathJax base + ams +
boldsymbol) cannot draw are converted here into an equivalent it draws, instead of being
refused. Display delimiters ($$...$$, \\[...\\], \\(...\\)) become inline `$...$`.
"""

import re

# command (without its backslash) -> its replacement; only whole command names are replaced
CONVERSIONS = {
    "coloneqq": ":=",
    "eqqcolon": "=:",
    "argmin": "\\operatorname*{argmin}",
    "argmax": "\\operatorname*{argmax}",
    "eqdef": "\\overset{\\text{déf}}{=}",
    "defeq": "\\overset{\\text{déf}}{=}",
    "R": "\\mathbb{R}",
    "N": "\\mathbb{N}",
    "Z": "\\mathbb{Z}",
    "Q": "\\mathbb{Q}",
    "C": "\\mathbb{C}",
    "bm": "\\boldsymbol",
    "dd": "\\mathrm{d}",
}
_COMMAND = r"\\([A-Za-z]+)(?![A-Za-z])"


def convert_formula(tex: str) -> str:
    return re.sub(_COMMAND, lambda m: CONVERSIONS.get(m.group(1), m.group(0)), tex)


def convert(text: str) -> str:
    """The text with every formula made displayable (see the module doc)."""
    text = re.sub(r"\$\$(.+?)\$\$", r"$\1$", text, flags=re.S)
    text = re.sub(r"\\\[(.+?)\\\]", r"$\1$", text, flags=re.S)
    text = re.sub(r"\\\((.+?)\\\)", r"$\1$", text, flags=re.S)
    return re.sub(r"\$([^$]+)\$", lambda m: "$" + convert_formula(m.group(1)) + "$", text)
