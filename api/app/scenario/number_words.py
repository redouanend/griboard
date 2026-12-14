"""Numbers said or written in French words (« vingt-cinq », « cent vingt-cinq », « deux mille »,
« onze virgule dix-huit », « zéro virgule zéro cinq »), read by the code.

One reading, shared (R40): Q8 compares what is said with what is written
(`generation.ecrit_oral`), R40 translates a student's answer into digits before it is judged
(`scenario.answers.student_math`). Tokens are plain words (lower case, no accent); a token that
is not a number word ends a number. Never Python's evaluation.
"""

from __future__ import annotations

UNITS = {
    "zero": 0,
    "un": 1,
    "une": 1,
    "deux": 2,
    "trois": 3,
    "quatre": 4,
    "cinq": 5,
    "six": 6,
    "sept": 7,
    "huit": 8,
    "neuf": 9,
    "dix": 10,
    "onze": 11,
    "douze": 12,
    "treize": 13,
    "quatorze": 14,
    "quinze": 15,
    "seize": 16,
    "vingt": 20,
    "vingts": 20,
    "trente": 30,
    "quarante": 40,
    "cinquante": 50,
    "soixante": 60,
}
SCALES = {"cent": 100, "cents": 100, "mille": 1000, "million": 10**6, "millions": 10**6}


def _joins(current: int, value: int) -> bool:
    """May `value` be added to the number read so far (« vingt » + « cinq », « soixante » +
    « quinze », « cent » + « vingt »)? « cinq cinq » is two numbers, not ten."""
    if current == 0:
        return True
    rest = current % 100
    if rest == 0:
        return value < 100  # « cent vingt », « deux mille cinq »
    if rest in (60, 80):
        return value < 20  # « soixante-quinze », « quatre-vingt-douze »
    if rest % 10 == 0:
        return value < 10  # « vingt-cinq », « dix-huit », « soixante-dix-sept »
    return False


def _integer(tokens: list[str], i: int) -> tuple[int, int]:
    """The whole number said from `tokens[i]`, and the index after it (`i` if none)."""
    n = len(tokens)
    if i < n and tokens[i] == "zero":
        return 0, i + 1  # « zéro » stands alone
    total, current, start = 0, 0, i
    while i < n:
        w = tokens[i]
        if w in UNITS and w != "zero":
            value = UNITS[w]
            if w in ("vingt", "vingts") and current % 100 == 4:  # quatre-vingt(s)
                current += 76
            elif i == start or _joins(current, value):
                current += value
            else:
                break
        elif w in SCALES:
            scale = SCALES[w]
            if scale == 100:
                if current >= 100:
                    break
                current = max(current, 1) * 100
            else:
                total += max(current, 1) * scale
                current = 0
        elif (
            w == "et"
            and i > start
            and current % 10 == 0
            and current % 100 >= 20
            and i + 1 < n
            and tokens[i + 1] in ("un", "une", "onze")
        ):
            pass  # « vingt et un », « soixante et onze »
        else:
            break
        i += 1
    return total + current, i


def _decimals(tokens: list[str], i: int) -> tuple[str, int]:
    """The decimals said after « virgule » (`tokens[i]` is the first word after it): « cinq »,
    « dix-huit », « zéro cinq » (05), « trois cinq » (35, digit by digit)."""
    n = len(tokens)
    lead = ""
    while i < n and tokens[i] == "zero":
        lead += "0"
        i += 1
    if i >= n or tokens[i] not in UNITS:
        return lead, i
    if UNITS[tokens[i]] < 10 and i + 1 < n and tokens[i + 1] in UNITS:
        if 0 < UNITS[tokens[i + 1]] < 10:  # digit by digit: « trois cinq »
            out = ""
            while i < n and tokens[i] in UNITS and UNITS[tokens[i]] < 10:
                out += str(UNITS[tokens[i]])
                i += 1
            return lead + out, i
    value, end = _integer(tokens, i)
    return lead + str(value), end


def number_spans(tokens: list[str]) -> list[tuple[int, int, str]]:
    """The numbers said in words: (first token, index after the last token, digits). Digits
    use a decimal comma (« onze virgule dix-huit » -> « 11,18 »)."""
    out: list[tuple[int, int, str]] = []
    n = len(tokens)
    i = 0
    while i < n:
        if tokens[i] not in UNITS and tokens[i] not in SCALES:
            i += 1
            continue
        start = i
        value, i = _integer(tokens, i)
        number = str(value)
        if i + 1 < n and tokens[i] == "virgule" and tokens[i + 1] in UNITS:
            decimals, end = _decimals(tokens, i + 1)
            if decimals:
                number, i = f"{number},{decimals}", end
        out.append((start, i, number))
    return out
