"""S10: Office equations (OMML, `m:oMath`) -> LaTeX, for the simple ones.

Handled: runs, fractions, powers and indices, roots, delimiters, n-ary operators (sums,
integrals), functions, accents, bars, matrices, equation arrays, limits, boxes. Anything else
makes `to_latex` return `(linear text, False)`: the caller keeps it marked « [formule] ».
Unicode symbols are written as LaTeX commands (SYMBOLS) so the board can show them.
"""

import xml.etree.ElementTree as ET

M = "{http://schemas.openxmlformats.org/officeDocument/2006/math}"

SYMBOLS = {
    "α": r"\alpha",
    "β": r"\beta",
    "γ": r"\gamma",
    "δ": r"\delta",
    "ε": r"\varepsilon",
    "ϵ": r"\epsilon",
    "ζ": r"\zeta",
    "η": r"\eta",
    "θ": r"\theta",
    "ι": r"\iota",
    "κ": r"\kappa",
    "λ": r"\lambda",
    "μ": r"\mu",
    "ν": r"\nu",
    "ξ": r"\xi",
    "π": r"\pi",
    "ρ": r"\rho",
    "σ": r"\sigma",
    "τ": r"\tau",
    "υ": r"\upsilon",
    "φ": r"\varphi",
    "ϕ": r"\phi",
    "χ": r"\chi",
    "ψ": r"\psi",
    "ω": r"\omega",
    "Γ": r"\Gamma",
    "Δ": r"\Delta",
    "Θ": r"\Theta",
    "Λ": r"\Lambda",
    "Ξ": r"\Xi",
    "Π": r"\Pi",
    "Σ": r"\Sigma",
    "Φ": r"\Phi",
    "Ψ": r"\Psi",
    "Ω": r"\Omega",
    "≤": r"\leq",
    "≥": r"\geq",
    "≠": r"\neq",
    "≈": r"\approx",
    "≡": r"\equiv",
    "∞": r"\infty",
    "→": r"\to",
    "←": r"\leftarrow",
    "⇒": r"\Rightarrow",
    "⇔": r"\Leftrightarrow",
    "↔": r"\leftrightarrow",
    "×": r"\times",
    "·": r"\cdot",
    "⋅": r"\cdot",
    "÷": r"\div",
    "±": r"\pm",
    "∓": r"\mp",
    "∈": r"\in",
    "∉": r"\notin",
    "⊂": r"\subset",
    "⊆": r"\subseteq",
    "∪": r"\cup",
    "∩": r"\cap",
    "∅": r"\emptyset",
    "∀": r"\forall",
    "∃": r"\exists",
    "∂": r"\partial",
    "∇": r"\nabla",
    "√": r"\surd",
    "∑": r"\sum",
    "∏": r"\prod",
    "∫": r"\int",
    "∬": r"\iint",
    "∮": r"\oint",
    "′": "'",
    "″": "''",
    "−": "-",
    "∗": "*",
    "…": r"\ldots",
    "⋯": r"\cdots",
    "ℝ": r"\mathbb{R}",
    "ℕ": r"\mathbb{N}",
    "ℤ": r"\mathbb{Z}",
    "ℚ": r"\mathbb{Q}",
    "ℂ": r"\mathbb{C}",
    "°": r"^{\circ}",
    "∘": r"\circ",
    "⊥": r"\perp",
    "∥": r"\parallel",
    "∠": r"\angle",
    "≪": r"\ll",
    "≫": r"\gg",
    "∝": r"\propto",
    "¬": r"\neg",
    "∧": r"\wedge",
    "∨": r"\vee",
    "⟨": r"\langle",
    "⟩": r"\rangle",
}
NARY = {
    "∑": r"\sum",
    "∏": r"\prod",
    "∫": r"\int",
    "∬": r"\iint",
    "∭": r"\iiint",
    "∮": r"\oint",
    "⋃": r"\bigcup",
    "⋂": r"\bigcap",
}
ACCENTS = {
    "̂": r"\hat",
    "̃": r"\tilde",
    "̄": r"\bar",
    "⃗": r"\vec",
    "̇": r"\dot",
    "̈": r"\ddot",
    "^": r"\hat",
    "~": r"\tilde",
    "→": r"\vec",
}
DELIMS = {
    "(": "(",
    ")": ")",
    "[": "[",
    "]": "]",
    "{": r"\{",
    "}": r"\}",
    "|": "|",
    "‖": r"\|",
    "⟨": r"\langle",
    "⟩": r"\rangle",
    "⌊": r"\lfloor",
    "⌋": r"\rfloor",
    "⌈": r"\lceil",
    "⌉": r"\rceil",
    "": ".",
}
FUNCTIONS = {
    "sin",
    "cos",
    "tan",
    "ln",
    "log",
    "exp",
    "lim",
    "max",
    "min",
    "sup",
    "inf",
    "det",
    "arcsin",
    "arccos",
    "arctan",
    "sinh",
    "cosh",
    "tanh",
    "cot",
    "sec",
    "csc",
}


class Unsupported(Exception):
    pass


def _val(el: ET.Element | None, prop: str, default: str) -> str:
    if el is None:
        return default
    node = el.find(f"{M}{prop}")
    if node is None:
        return default
    return node.get(f"{M}val", default)


def _symbols(text: str) -> str:
    out = []
    for c in text:
        cmd = SYMBOLS.get(c)
        out.append(cmd + " " if cmd and cmd[-1].isalpha() else cmd if cmd else c)
    return "".join(out)


def _run(el: ET.Element) -> str:
    text = "".join(t.text or "" for t in el.iter(f"{M}t"))
    for name in sorted(FUNCTIONS, key=len, reverse=True):
        if text == name:
            return f"\\{name} "
    return _symbols(text)


def _arg(el: ET.Element | None) -> str:
    return _children(el) if el is not None else ""


def _children(el: ET.Element) -> str:
    return "".join(_node(c) for c in el).strip()


def _node(el: ET.Element) -> str:  # noqa: C901 - one branch per OMML element
    tag = el.tag.replace(M, "")
    if not el.tag.startswith(M):
        return ""  # Word run properties, bookmarks...
    if tag in (
        "rPr",
        "ctrlPr",
        "fPr",
        "sSupPr",
        "sSubPr",
        "sSubSupPr",
        "radPr",
        "dPr",
        "naryPr",
        "funcPr",
        "accPr",
        "barPr",
        "mPr",
        "eqArrPr",
        "limLowPr",
        "limUppPr",
        "boxPr",
        "borderBoxPr",
        "oMathParaPr",
        "groupChrPr",
        "sPrePr",
    ):
        return ""
    if tag == "r":
        return _run(el)
    if tag in (
        "oMath",
        "oMathPara",
        "e",
        "num",
        "den",
        "sup",
        "sub",
        "deg",
        "fName",
        "lim",
        "box",
        "borderBox",
    ):
        return _children(el)
    if tag == "f":
        return rf"\frac{{{_arg(el.find(M + 'num'))}}}{{{_arg(el.find(M + 'den'))}}}"
    if tag == "sSup":
        return f"{{{_arg(el.find(M + 'e'))}}}^{{{_arg(el.find(M + 'sup'))}}}"
    if tag == "sSub":
        return f"{{{_arg(el.find(M + 'e'))}}}_{{{_arg(el.find(M + 'sub'))}}}"
    if tag == "sSubSup":
        e, sub, sup = (_arg(el.find(M + k)) for k in ("e", "sub", "sup"))
        return f"{{{e}}}_{{{sub}}}^{{{sup}}}"
    if tag == "sPre":
        e, sub, sup = (_arg(el.find(M + k)) for k in ("e", "sub", "sup"))
        return f"{{}}_{{{sub}}}^{{{sup}}}{{{e}}}"
    if tag == "rad":
        deg = _arg(el.find(M + "deg"))
        e = _arg(el.find(M + "e"))
        return rf"\sqrt[{deg}]{{{e}}}" if deg else rf"\sqrt{{{e}}}"
    if tag == "d":
        pr = el.find(M + "dPr")
        beg, end = _val(pr, "begChr", "("), _val(pr, "endChr", ")")
        sep = _val(pr, "sepChr", "|")
        if beg not in DELIMS or end not in DELIMS:
            raise Unsupported(f"delimiter {beg}{end}")
        inner = f" {DELIMS.get(sep, sep)} ".join(_arg(e) for e in el.findall(M + "e"))
        return rf"\left{DELIMS[beg]} {inner} \right{DELIMS[end]}"
    if tag == "nary":
        pr = el.find(M + "naryPr")
        op = NARY.get(_val(pr, "chr", "∫"))
        if op is None:
            raise Unsupported("n-ary operator")
        sub, sup = _arg(el.find(M + "sub")), _arg(el.find(M + "sup"))
        out = op + (f"_{{{sub}}}" if sub else "") + (f"^{{{sup}}}" if sup else "")
        return f"{out} {_arg(el.find(M + 'e'))}"
    if tag == "func":
        name = _arg(el.find(M + "fName")).strip()
        return f"{name} {_arg(el.find(M + 'e'))}"
    if tag == "acc":
        chr_ = _val(el.find(M + "accPr"), "chr", "̂")
        cmd = ACCENTS.get(chr_)
        if cmd is None:
            raise Unsupported("accent")
        return f"{cmd}{{{_arg(el.find(M + 'e'))}}}"
    if tag == "bar":
        pos = _val(el.find(M + "barPr"), "pos", "bot")
        cmd = r"\overline" if pos == "top" else r"\underline"
        return f"{cmd}{{{_arg(el.find(M + 'e'))}}}"
    if tag in ("limLow", "limUpp"):
        e, lim = _arg(el.find(M + "e")), _arg(el.find(M + "lim"))
        return f"{e}_{{{lim}}}" if tag == "limLow" else f"{e}^{{{lim}}}"
    if tag == "groupChr":
        return _arg(el.find(M + "e"))
    if tag == "m":
        rows = [" & ".join(_arg(e) for e in mr.findall(M + "e")) for mr in el.findall(M + "mr")]
        return r"\begin{matrix} " + r" \\ ".join(rows) + r" \end{matrix}"
    if tag == "eqArr":
        rows = [_arg(e) for e in el.findall(M + "e")]
        return r"\begin{aligned} " + r" \\ ".join(rows) + r" \end{aligned}"
    raise Unsupported(tag)


def linear(el: ET.Element) -> str:
    return "".join(t.text or "" for t in el.iter(f"{M}t"))


def to_latex(el: ET.Element) -> tuple[str, bool]:
    """(LaTeX, True), or (the linear text of the equation, False) when it is not simple."""
    try:
        out = " ".join(_node(el).split())
    except Unsupported:
        return linear(el), False
    return out.replace("{ ", "{").replace(" }", "}"), True
