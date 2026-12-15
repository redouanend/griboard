"""R43 (trial of 15/12): the end of a sentence built by the code around a text of the model.

« Étape suivante : 1) À ton avis, on fait quoi ?. »: the code added « . » after a title that
already ended on « ? ». One function, used wherever the code closes such a sentence (its twin
in the browser: `web/src/lib/lesson/ponctuation.ts`)."""

from __future__ import annotations

# a sentence already ended: never a « . » after these (« … » and « ... » too)
END_MARKS = ".?!:…;"
# closing marks that may follow the end of a sentence (« Pourquoi ? » », « (voir plus haut.) »)
_CLOSERS = "»)]\"'’   "


def ponctue(text: str, mark: str = ".") -> str:
    """`text` ended by `mark`, unless it already ends a sentence (« ? », « ! », « : », « … »,
    « . », also before a closing quote or bracket). Spaces at the end are dropped; an empty
    text stays empty."""
    out = text.rstrip()
    if not out:
        return ""
    if out.rstrip(_CLOSERS)[-1:] in tuple(END_MARKS):
        return out
    return out + mark
