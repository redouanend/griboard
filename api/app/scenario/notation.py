"""R4 (night test of 10/12, points 44 and 45): what the model writes is shown the way a teacher
writes it, never as raw notation.

- An indexed quantity written in plain text on the board (`x_j^(i)`, `x_{j}^{(i)}`, `θ_j`,
  `ε^(i)`) becomes an inline formula (`$x_j^{(i)}$`): texts, list items, axis labels, the
  question and its choices (the « À toi » box is drawn on the board).
- Markdown emphasis the board does not know (`*mot*`, `_mot_`) loses its marks; `**gras**`
  stays in board texts (the board writes it in bold).
- The spoken sentences (`say`, the subtitles) lose every emphasis mark (`*`, `**`): the voice
  never reads them and the subtitles never show them. The notation in them stays (the web
  writes it with indices, `lib/lesson/notation.ts`).

Applied to each raw step before it is read (`slips.fix_slips`); each change is a fix.
"""

import re
from typing import Any

Fix = tuple[str, str, str]

_rx = re.compile  # patterns only (no Python evaluation anywhere)
GREEK_TEX = {
    "α": r"\alpha", "β": r"\beta", "γ": r"\gamma", "δ": r"\delta", "ε": r"\varepsilon",
    "ϵ": r"\epsilon", "ζ": r"\zeta", "η": r"\eta", "θ": r"\theta", "λ": r"\lambda",
    "μ": r"\mu", "ν": r"\nu", "ξ": r"\xi", "ρ": r"\rho", "σ": r"\sigma", "τ": r"\tau",
    "φ": r"\varphi", "ϕ": r"\phi", "χ": r"\chi", "ψ": r"\psi", "ω": r"\omega",
    "Δ": r"\Delta", "Σ": r"\Sigma", "Ω": r"\Omega", "Φ": r"\Phi",
}  # fmt: skip
_BASE = r"(?<![A-Za-z0-9\\])([A-Za-z]|[" + "".join(GREEK_TEX) + r"])"
_IDX = r"[A-Za-z0-9]{1,3}"
_SUB = rf"_(?:\{{({_IDX}(?:,{_IDX})?)\}}|({_IDX}))"
_SUP = rf"\^(?:\{{\(?({_IDX})\)?\}}|\(({_IDX})\)|([0-9A-Za-z]))"
# what must never be touched: formulas, live values
_PROTECTED = _rx(r"(\$[^$]*\$|\{\{.*?\}\})")
_SINGLE_EMPHASIS = _rx(r"(?<![*\w])\*(?![*\s])([^*\n]{1,120}?)(?<!\s)\*(?![*\w])")
_UNDERSCORE_EMPHASIS = _rx(r"(?<![\w$\\])_([A-Za-zÀ-ÿ][^_\n$]{0,118}?)_(?![\w])")


def _tex(match: re.Match) -> str:
    base = GREEK_TEX.get(match[1], match[1])
    groups = match.groups()[1:]
    # groups: (sub braces, sub plain, sup braces, sup paren, sup plain) then the same reversed
    if match.group(0)[len(match[1])] == "_":
        sub = groups[0] or groups[1]
        sup_b, sup_p, sup_l = groups[2], groups[3], groups[4]
    else:
        sup_b, sup_p, sup_l = groups[5], groups[6], groups[7]
        sub = groups[8] or groups[9]
    out = base
    if sub:
        out += "_{" + sub + "}" if len(sub) > 1 else "_" + sub
    if sup_b or sup_p:
        out += "^{(" + (sup_b or sup_p) + ")}"
    elif sup_l:
        out += "^" + sup_l
    if base.startswith("\\") and not (sub or sup_b or sup_p or sup_l):
        return match.group(0)
    return out


def _indexed_groups() -> re.Pattern:
    """The same pattern with both orders spelled out (sub then exponent, exponent then sub)."""
    first = rf"{_SUB}(?:{_SUP})?"
    second = rf"{_SUP}(?:{_SUB})?"
    return _rx(_BASE + rf"(?:{first}|{second})(?![A-Za-z0-9_^])")


_INDEXED = _indexed_groups()


def board_text(text: str) -> str:
    """A text written on the board: indexed quantities as inline formulas, the emphasis the
    board does not know without its marks (`**` kept)."""
    parts = _PROTECTED.split(text)
    out = []
    for k, part in enumerate(parts):
        if k % 2:
            out.append(part)
            continue
        part = _SINGLE_EMPHASIS.sub(r"\1", part)
        part = _UNDERSCORE_EMPHASIS.sub(r"\1", part)
        part = _INDEXED.sub(lambda m: f"${_tex(m)}$", part)
        out.append(part)
    return "".join(out)


def spoken(text: str) -> str:
    """A spoken sentence (voice and subtitles): no emphasis mark at all."""
    text = text.replace("**", "")
    return _SINGLE_EMPHASIS.sub(r"\1", text)


_TEXT_KEYS = ("text", "xlabel", "ylabel", "label", "ask")


def _walk(node: Any, step_id: str, fixes: list[Fix]) -> None:
    if isinstance(node, list):
        for value in node:
            _walk(value, step_id, fixes)
        return
    if not isinstance(node, dict):
        return
    el_id = node.get("id") if isinstance(node.get("id"), str) else ""
    for key, value in list(node.items()):
        if key == "say" and isinstance(value, str):
            new = spoken(value)
            if new != value:
                node[key] = new
                fixes.append((step_id, el_id, "markdown marks removed from a spoken sentence"))
        elif key in _TEXT_KEYS and isinstance(value, str):
            new = board_text(value)
            if new != value:
                node[key] = new
                fixes.append((step_id, el_id, f"notation of `{key}` written for the board"))
        elif key in ("items", "choices") and isinstance(value, list):
            new_list = [board_text(v) if isinstance(v, str) else v for v in value]
            if new_list != value:
                node[key] = new_list
                fixes.append((step_id, el_id, f"notation of `{key}` written for the board"))
        elif key not in ("tex", "expr", "value", "id", "ids", "fn", "f"):
            _walk(value, step_id, fixes)


def fix_notation(raw: dict, step_id: str) -> list[Fix]:
    """The raw step written the way a teacher writes (in place); the fixes made."""
    fixes: list[Fix] = []
    _walk(raw, step_id, fixes)
    return fixes
