// G2 (DECISIONS 10/12 18 h 10): the start screen of a lesson « au fil ». Gribou, big in the
// middle of the board, draws; under it a bar of 4 notches tied to the real stages of the
// server: « Je lis ton cours (page N) », « J'écris le plan », « Je prépare le tableau », « Je
// chauffe ma voix ». A notch is ticked only once its stage is really over (an event received,
// a step prepared, a voice there): never an invented share. As soon as the programme starts
// being written, Gribou fades away.

export type NotchKey = "lecture" | "plan" | "tableau" | "voix";

export interface Notch {
  key: NotchKey;
  label: string;
  done: boolean;
}

/** What the browser knows of the start, each field set by a real event. */
export interface StartFacts {
  document: boolean; // a document is read first (no document: no reading notch)
  course: boolean; // a course (a notion, « Mon examen »): « ton cours », else « ton document »
  pages: readonly number[]; // the pages being read (event `progression` of the API)
  read: boolean; // event `lecture`: the reading is over
  plan: boolean; // event `header`: the plan is written
  board: boolean; // the board of the programme is laid out (prepared with its step)
  voiceOn: boolean; // the « Voix » setting (off: no voice notch)
  voice: boolean; // the voice of the programme is there (or its making is over)
}

/** « page 3 », « pages 3 et 4 », « pages 3 à 7 »; several runs: « pages 2, 5 et 6 ». */
export function pagesText(pages: readonly number[]): string {
  const list = [...new Set(pages.filter((n) => Number.isInteger(n) && n > 0))].sort((a, b) => a - b);
  if (!list.length) return "";
  if (list.length === 1) return `page ${list[0]}`;
  const run = list.every((n, i) => i === 0 || n === list[i - 1] + 1);
  if (run && list.length > 2) return `pages ${list[0]} à ${list[list.length - 1]}`;
  return `pages ${list.slice(0, -1).join(", ")} et ${list[list.length - 1]}`;
}

export function readingLabel(course: boolean, pages: readonly number[]): string {
  const what = course ? "Je lis ton cours" : "Je lis ton document";
  const where = pagesText(pages);
  return where ? `${what} (${where})` : what;
}

/** The notches of the bar, in order; each one ticked only by its own fact, and only once the
 * ones before it are (the voice may come before the board is laid out: the bar still fills
 * from left to right, never ahead of what is over). */
export function startNotches(f: StartFacts): Notch[] {
  const notches = ownNotches(f);
  let before = true;
  return notches.map((n) => {
    before = before && n.done;
    return { ...n, done: before };
  });
}

function ownNotches(f: StartFacts): Notch[] {
  const notches: Notch[] = [];
  if (f.document) notches.push({ key: "lecture", label: readingLabel(f.course, f.pages), done: f.read });
  notches.push({ key: "plan", label: "J'écris le plan", done: f.plan });
  notches.push({ key: "tableau", label: "Je prépare le tableau", done: f.board });
  if (f.voiceOn) notches.push({ key: "voix", label: "Je chauffe ma voix", done: f.voice });
  return notches;
}

/** The notch being worked on: the first one not ticked (null: all ticked). */
export function currentNotch(notches: readonly Notch[]): NotchKey | null {
  return notches.find((n) => !n.done)?.key ?? null;
}

/** The pages of an event `progression` (`etape` = « lecture »), read with care. */
export function readProgress(raw: unknown): number[] | null {
  const ev = raw as { etape?: unknown; pages?: unknown } | null;
  if (!ev || ev.etape !== "lecture") return null;
  return Array.isArray(ev.pages) ? ev.pages.filter((n): n is number => typeof n === "number" && Number.isInteger(n) && n > 0) : [];
}

export interface StartScreen {
  shown: boolean; // Gribou in the middle and the bar
  gone: boolean; // the programme started: Gribou fades away (then nothing)
}

/** When the start screen shows: from the first instant of a new lesson until the programme
 * starts; never over a card (tutors, exercises, missing figure), an error, a refusal, a guard,
 * nor for a lesson taken up again (a page loaded again: its board is already written). */
export function startScreen(s: {
  resumed: boolean;
  blocked: boolean; // a card, an error, a refusal, a guard
  programme: boolean; // the programme (or a later step) started playing
}): StartScreen {
  if (s.resumed) return { shown: false, gone: true };
  if (s.programme) return { shown: false, gone: true };
  return { shown: !s.blocked, gone: false };
}
