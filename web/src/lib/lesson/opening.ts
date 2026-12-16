// S11g2: a lesson « au fil » starts on the board. The player adds two steps before the ones
// the model writes:
// - `accueil`: « Bonjour {prénom} ! » then (S11h) a sentence of the tutor while the lesson is
//   written (`wait`: « Installe-toi, je prépare le tableau… »), the voice `_debut` of the API,
//   the board still blank;
//   it is there as soon as the session is, before the header (a provisional header);
// - `programme`, once the header came: « Aujourd'hui, on voit … » while the title is written
//   (bold, size l), then « Au programme … » while the plan is written in the margin (an aside
//   list, one item per step of the plan: the passages through the plan of S11f use it).
// Their texts come from the API (`hello` of the session, `start` of the header: the same as
// the ones said). Their plan entries are hidden from the progress bar and the plan.
import type { Scenario } from "@/lib/scenario/types";

import { ponctue } from "./ponctuation";
import { offProgramme, unprefixed } from "./titres";
import { filScenario, type FilState } from "./fil";

type Header = Scenario["header"];
type Step = Scenario["steps"][number];
type PlanItem = Header["plan"][number];

export const ACCUEIL = "accueil";
export const PROGRAMME = "programme";
export const OPENING = new Set([ACCUEIL, PROGRAMME]);
const ITEMS_MAX = 8; // a list holds 8 items at most (ListEl)
const TITLE_MAX = 120; // Header.title (S13q: the title of a document read can be longer)

export interface OpeningTexts {
  hello: string; // « Bonjour … ! » ("" : not known yet)
  wait?: string; // S11h: the tutor's sentence after it ("": none)
  start: string[]; // « Aujourd'hui, on voit … », « Au programme … » (S13zf: then its rest, if long)
  title?: string; // S09: the title of the document read, in the top pill before the header
}

/** How many opening steps lead `steps` (0, 1 or 2). */
export function openingCount(steps: readonly { id: string }[]): number {
  let n = 0;
  while (n < steps.length && OPENING.has(steps[n].id)) n++;
  return n;
}

/** S13zf: a sentence of the opening (« Bonjour … ! », « D'accord, on continue sans la figure »,
 * the programme) whose voice failed, the voice on: it is not shown in the subtitle either (a
 * sentence shown there is always said). Voice off: shown, the student reads. */
export function unsaidOpening(stepId: string, hasAudio: boolean, voiceOn: boolean): boolean {
  return voiceOn && OPENING.has(stepId) && !hasAudio;
}

const item = (id: string, dur: number): PlanItem => ({ id, title: id === ACCUEIL ? "Accueil" : "Programme", kind: "explain", dur }) as PlanItem;
const mini = (id: string) => /^q\d+t?$/.test(id); // S13b: `q1t`, the rest of a step cut by `q1`

function accueil(hello: string, wait = ""): Step {
  const beats = [{ say: hello, do: [] }, ...(wait ? [{ say: wait, do: [] }] : [])];
  return { id: ACCUEIL, kind: "explain", beats } as unknown as Step;
}

/** V1 (DECISIONS 10/12 17 h 50): the programme is only written, not read, when step 1 is
 * already ready (its voice there, voice on): one beat, « Aujourd'hui, on voit … » while the
 * title and the plan are written. Otherwise it is read (no blank while step 1 is coming). */
export function quietProgramme(step1: { id: string } | undefined, voiced: (stepId: string) => boolean): boolean {
  return !!step1 && voiced(step1.id);
}

/** V1: whether a programme step (as prepared) is the quiet one (written, not read). */
export function isQuietProgramme(step: { id: string; beats?: readonly unknown[] } | undefined): boolean {
  return !!step && step.id === PROGRAMME && (step.beats?.length ?? 0) === 1;
}

function programme(header: Header, start: string[], first?: readonly PlanItem[], quiet = false): Step {
  // S13zb: the plan as it was first written: a change of plan strikes lines and writes the new
  // ones under them (a beat of the API at the start of the next step), never rewrites this list
  const off = offProgramme(first ?? header.plan); // R48: the method question the code added is no line
  const items = (first ?? header.plan).filter((p) => !mini(p.id) && !off.has(p.id)).map((p) => unprefixed(p.title)).slice(0, ITEMS_MAX); // R43: the programme numbers
  // S13zf: a long programme is said over several beats (the API cuts it): the plan is written
  // during the first, the next ones are only said
  const [today, plan, ...more] = start;
  const title = { do: "draw", el: { type: "text", id: "g_titre", text: header.title, bold: true, size: "l" } };
  const list = [
    { do: "draw", el: { type: "text", id: "g_prog_t", text: "**Au programme**", aside: true } },
    { do: "draw", el: { type: "list", id: "g_prog", ordered: true, items, aside: true } },
  ];
  if (quiet) {
    // V1: written without being read: the title said, the plan written in the same beat
    const beats = [{ say: today || ponctue(`Aujourd'hui, on voit : ${header.title}`), do: [title, ...list] }];
    return { id: PROGRAMME, kind: "explain", beats } as unknown as Step;
  }
  const beats = [
    { say: today || ponctue(`Aujourd'hui, on voit : ${header.title}`), do: [title] },
    { say: plan || "Au programme.", do: list },
    ...more.filter(Boolean).map((say) => ({ say, do: [] })),
  ];
  return { id: PROGRAMME, kind: "explain", beats } as unknown as Step;
}

/** The lesson to prepare: the opening steps, then the steps written so far. Null: nothing to
 * show yet (no session). */
export function openingScenario(
  fil: FilState,
  texts: OpeningTexts,
  base: { mode: Header["mode"]; lang?: string },
  quiet = false,
): (Scenario & { fil: { sans_solution: string[] } }) | null {
  if (!texts.hello) return null;
  // R18: the mini-steps written on the page of another one, sent to the layout
  // A2: and each answer zone level with the element it explains
  const sent = filScenario(fil)?.fil;
  const fil_ = { sans_solution: fil.hidden, ...(sent?.pages ? { pages: sent.pages } : {}), ...(sent?.ancres ? { ancres: sent.ancres } : {}) };
  if (!fil.header) {
    // the header is not there yet: the greeting alone, under a provisional header
    const header = { version: 1, lang: base.lang ?? "fr", layout: "cahier", title: texts.title?.slice(0, TITLE_MAX).trim() || "Leçon", mode: base.mode, plan: [item(ACCUEIL, 2)] };
    return { header, steps: [accueil(texts.hello, texts.wait)], fil: fil_ } as unknown as Scenario & { fil: { sans_solution: string[] } };
  }
  const header = { ...fil.header, plan: [item(ACCUEIL, 2), item(PROGRAMME, 10), ...fil.header.plan] } as Header;
  const steps = [accueil(texts.hello, texts.wait), programme(fil.header, texts.start, fil.first, quiet), ...fil.steps];
  return { header, steps, fil: fil_ } as Scenario & { fil: { sans_solution: string[] } };
}
