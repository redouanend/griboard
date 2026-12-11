/** R20 (feedback 91): a lesson survives a restart of the API (its state is kept in the
 * database, reloaded on the next request). « Elle a expiré » is said only for a lesson really
 * gone (unknown, or idle for more than a day); then the board kept in this browser can be
 * replayed without any call, beside « Nouvelle leçon ». */

export const RESUME_BOARD = "Reprendre ce tableau";
export const NEW_LESSON = "Nouvelle leçon";

export interface GoneChoice {
  action: "resume-board" | "new-lesson";
  label: string;
  href: string;
}

/** The page of the lesson `id` loaded again: the API answers 404, the copy kept in this browser
 * is replayed (`Reread`, nothing generated). */
export function resumeBoardHref(id: string, href: string): string {
  const url = new URL(href, "http://localhost");
  url.searchParams.set("session", id);
  return `${url.pathname}${url.search}`;
}

/** The buttons under « Cette leçon n'est plus disponible » (in this order). */
export function goneChoices(id: string, hasCopy: boolean, href: string): GoneChoice[] {
  const out: GoneChoice[] = [];
  if (id && hasCopy) out.push({ action: "resume-board", label: RESUME_BOARD, href: resumeBoardHref(id, href) });
  out.push({ action: "new-lesson", label: NEW_LESSON, href: "/lecon/nouvelle" });
  return out;
}
