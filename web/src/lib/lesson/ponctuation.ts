// R43 (trial of 15/12): the end of a sentence built by the code around a text of the model:
// never « ?. » (« Étape suivante : 1) À ton avis, on fait quoi ?. »). Twin of
// api/app/scenario/ponctuation.py (`ponctue`).

const END_MARKS = ".?!:…;";
const CLOSERS = /[»)\]"'’\s  ]+$/u;

/** `text` ended by `mark`, unless it already ends a sentence (« ? », « ! », « : », « … », « . »,
 * also before a closing quote or bracket). Spaces at the end dropped; empty stays empty. */
export function ponctue(text: string, mark = "."): string {
  const out = text.trimEnd();
  if (!out) return "";
  const last = out.replace(CLOSERS, "").slice(-1);
  return last && END_MARKS.includes(last) ? out : out + mark;
}
