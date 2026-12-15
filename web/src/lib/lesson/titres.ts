// R43 (trial of 15/12): the list prefixes a model copies from the statement into the titles of
// its plan (« 1) Temps de chute » → « 3. 1) Temps de chute » in the programme). Only the number
// of the programme is shown. Twin of api/app/scenario/titres.py (same pattern).

const PREFIX = new RegExp(
  "\\s*(?:" +
    "\\(\\s*(?:\\d{1,2}|[a-zA-Z]|[IVX]{1,4})\\s*\\)" + // (1) (a) (II)
    "|(?:\\d{1,2}(?:\\.\\d{1,2})*|[a-zA-Z]|[IVX]{1,4})\\s*[).]" + // 1) 1. 1.2) a) a. IV.
    "|(?:\\d{1,2}|[a-zA-Z]|[IVX]{1,4})\\s*[-–—]" + // 2- a - II –
    "|\\d{1,2}\\s*°" + // 1°
    "|Q\\s*\\d{1,2}\\s*[:).-]" + // Q1 : Q2)
    ")\\s+",
  "y",
);

/** The list prefixes at the start of `title` (several: « 3. 1) »), or "". */
export function listPrefix(title: string): string {
  let at = 0;
  for (;;) {
    PREFIX.lastIndex = at;
    const m = PREFIX.exec(title);
    if (!m) return title.slice(0, at);
    at = PREFIX.lastIndex;
  }
}

/** `title` without its list prefixes; a title that is only a prefix stays as it is. */
export function unprefixed(title: string): string {
  const head = listPrefix(title);
  if (!head) return title;
  const rest = title.slice(head.length).trim();
  return rest || title.trim();
}
