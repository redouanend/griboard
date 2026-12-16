// R43 (trial of 15/12): the list prefixes a model copies from the statement into the titles of
// its plan (« 1) Temps de chute » → « 3. 1) Temps de chute » in the programme). Only the number
// of the programme is shown.
// R46 (review V5, point 4): a prefix is removed only when a space then a letter follow it, never
// in a title with « = », and « 1° » is no longer a prefix (« 30° et 60° », « x - 3 = 0 » and
// « a - b au carré » lost their start).
// Twin of api/app/scenario/titres.py (same patterns); the cases both must pass:
// api/tests/fixtures/titres_cas.json.

// a numbered prefix: « 1) », « 1. », « 1.2) », « 1- », « 1 – », « (1) », « Q1 : », « Q2) »
const NUMBER = new RegExp(
  "\\s*(?:" +
    "\\(\\s*\\d{1,2}\\s*\\)" + // (1)
    "|\\d{1,2}(?:\\.\\d{1,2})*\\s*[).]" + // 1) 1. 1.2)
    "|\\d{1,2}\\s*[-–—]" + // 2- 2 –
    "|Q\\s*\\d{1,2}\\s*[:).-]" + // Q1 : Q2)
    ")\\s+",
  "y",
);
// a lettered prefix: « a) », « a. », « b- », « a - », « (a) », « I. », « IV) », « II – »; the
// « ) » and the « . » right after the letter (« x . y » is a product)
const LETTER = new RegExp(
  "\\s*(?:" +
    "\\(\\s*(?:[a-zA-Z]|[IVX]{1,4})\\s*\\)" + // (a) (II)
    "|(?:[a-zA-Z]|[IVX]{1,4})[).]" + // a) a. IV.
    "|(?:[a-zA-Z]|[IVX]{1,4})\\s*[-–—]" + // a - II –
    ")\\s+",
  "y",
);
// what must follow: a letter after a number; after a letter (it could be a quantity: « a - b au
// carré »), a word of two letters or more, or « À »
const LETTER_NEXT = /\p{L}/uy;
const WORD_NEXT = /\p{L}{2}|[Àà](?!\p{L})/uy;

function matchAt(rx: RegExp, text: string, at: number): number {
  rx.lastIndex = at;
  return rx.exec(text) ? rx.lastIndex : -1;
}

/** The list prefixes at the start of `title` (several: « 3. 1) »), or "".
 *  Only prefixes followed by a space then a letter; none in a title with « = » (a formula). */
export function listPrefix(title: string): string {
  if (title.includes("=")) return "";
  let at = 0;
  let end = 0;
  for (;;) {
    let next = matchAt(NUMBER, title, at);
    let follows = LETTER_NEXT;
    if (next < 0) {
      next = matchAt(LETTER, title, at);
      follows = WORD_NEXT;
    }
    if (next < 0) return title.slice(0, end);
    at = next;
    if (matchAt(follows, title, at) >= 0) end = at;
  }
}

/** `title` without its list prefixes (a prefix is always followed by a word). */
export function unprefixed(title: string): string {
  const head = listPrefix(title);
  return head ? title.slice(head.length).trim() : title;
}

// R48 (trial of 15/12, 17 h 40): the method question the code adds before the first question
// step of an exercise is no line of the programme (written, said, « Étape suivante : … ») and
// is not counted: it is asked at the start of the step that follows it. Twin of
// `off_programme` in `api/app/scenario/titres.py`.
export const METHOD_TITLE = "À ton avis, on fait quoi ?";
const PIECE = /^q\d+t?$/;

export function isMethodTitle(title: string): boolean {
  return unprefixed(title ?? "").toLowerCase() === METHOD_TITLE.toLowerCase();
}

/** The steps of the plan that are no line of the programme: id → id of the step they open
 * (the next step of the plan that is a line). */
export function offProgramme(plan: readonly { id: string; title: string }[]): Map<string, string> {
  const out = new Map<string, string>();
  let host: string | null = null;
  for (let k = plan.length - 1; k >= 0; k--) {
    const item = plan[k];
    if (PIECE.test(item.id)) continue;
    if (host !== null && isMethodTitle(item.title)) out.set(item.id, host);
    else host = item.id;
  }
  return out;
}
