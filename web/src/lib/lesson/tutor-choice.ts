// S14d: the card « Avec qui tu veux travailler ? », shown on the board while the lesson is
// written. First lesson (no tutor kept in the browser): the four tutors, the default one
// preselected. Later: the tutor kept, a short card (5 s) with « Changer », then the lesson
// starts. Pure helpers (tested by vitest); the card itself is TutorChoice.tsx.
import { chosenTutor, type Tutor, type TutorList } from "./tutors";

/** The home page asks for the card with this parameter of the lesson's address; a lesson
 * opened another way (next exercise, a page loaded again, the tests of the player) has none. */
export const CARD_PARAM = "carte";
export const CARD_TAIL = `&${CARD_PARAM}=1`;
/** How long the short card stays when the tutor is already chosen. */
export const KNOWN_MS = 5000; // 09/12 (Redouane): 2 s more to read « Tu travailles avec … »

export function wantsCard(params: URLSearchParams): boolean {
  return params.get(CARD_PARAM) === "1";
}

export type CardMode = "first" | "known";

/** What the card shows at first: every tutor (`first`) or the one kept (`known`). */
export function cardStart(list: TutorList, setting: string): { mode: CardMode; tutor: Tutor } {
  const known = !!setting && list.tutors.some((t) => t.id === setting);
  return { mode: known ? "known" : "first", tutor: chosenTutor(list, setting) };
}

/** The portrait drawn with the felt pen (web/public/tuteurs, from docs/design/tuteurs). */
export function portraitUrl(id: string): string {
  return `/tuteurs/${encodeURIComponent(id)}.svg`;
}

export function goLabel(name: string): string {
  return `C'est parti avec ${name}`;
}

/** Waits until `read` gives a value (the session of the lesson), at most `ms`. */
export async function waitFor<T>(read: () => T | "" | null | undefined, ms: number, step = 50,
  sleep: (ms: number) => Promise<void> = (t) => new Promise((r) => setTimeout(r, t))): Promise<T | null> {
  for (let waited = 0; ; waited += step) {
    const got = read();
    if (got) return got;
    if (waited >= ms) return null;
    await sleep(step);
  }
}
