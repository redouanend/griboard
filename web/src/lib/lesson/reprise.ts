// R49 (trial of 15/12, 17 h 55): the way back from an aside (an answer zone: « Explique-moi
// ça », a question answered on the board) was too sudden. A short bridge is said and shown in
// the subtitle (a phrase of the tutor already in the voice cache: no call added), the camera
// glides back to where the lesson was, then a short pause before the lesson goes on. Pure,
// tested by Vitest.
import type { Situation } from "./tutors";

/** The cached phrases said as the bridge (« Je reprends. », « D'accord, on continue. »). */
export const BRIDGE: Situation = "continue";
/** Shown (not said) when the phrase is not in the cache or the voice is off. */
export const BRIDGE_FALLBACK = "Bon, on reprend.";
/** The pause between the bridge and the lesson. */
export const BRIDGE_PAUSE_MS = 500;
const TITLE_MAX = 60;

/** The plan's title of the step the lesson goes back to, without its number (« 3. Le cœur »). */
export function bridgeTitle(plan: readonly { id: string; title: string }[], stepId: string | undefined): string {
  const title = plan.find((p) => p.id === stepId)?.title ?? "";
  const bare = title.replace(/^\s*\d+\s*[.)]\s*/, "").trim();
  return bare.length > TITLE_MAX ? `${bare.slice(0, TITLE_MAX).replace(/\s+\S*$/, "")}…` : bare;
}

/** The subtitle of the bridge: the phrase said, then where the lesson was (written only). */
export function bridgeLine(said: string, title: string): string {
  const phrase = said.trim() || BRIDGE_FALLBACK;
  return title ? `${phrase} On en était à : ${title}.` : phrase;
}

/** The step the lesson goes back to after the zone played at segment `seg`: the step of the
 * sentence cut (`cut`), else the first step after the zone that is not a mini-step's zone. */
export function bridgeTarget(lesson: readonly { stepId: string }[], seg: number, cut: number | null, inZone: (stepId: string) => boolean): string | undefined {
  if (cut !== null && lesson[cut]) return lesson[cut].stepId;
  for (let k = seg + 1; k < lesson.length; k++) if (!inZone(lesson[k].stepId)) return lesson[k].stepId;
  for (let k = seg - 1; k >= 0; k--) if (!inZone(lesson[k].stepId)) return lesson[k].stepId;
  return undefined;
}

/** R49: the elements written in the answer zones the lesson came back from: shown faded (the
 * board is not cluttered), full again when the student moves the view himself. */
export function fadedElements(steps: readonly { id: string; beats: readonly { do?: readonly unknown[] | null }[] }[], closed: ReadonlySet<string>, following: boolean): string[] {
  if (!following || !closed.size) return [];
  const out: string[] = [];
  for (const step of steps) {
    if (!closed.has(step.id)) continue;
    for (const beat of step.beats)
      for (const act of beat.do ?? []) {
        const a = act as { do?: unknown; el?: { id?: unknown } };
        if (a.do === "draw" && typeof a.el?.id === "string" && /^[A-Za-z0-9_-]+$/.test(a.el.id)) out.push(a.el.id);
      }
  }
  return out;
}

/** The style that fades them (ids checked above: letters, digits, « _ », « - » only). */
export function fadedCss(ids: readonly string[], steps: readonly string[]): string {
  const sel = [...ids.map((i) => `[data-el="${i}"]`), ...steps.filter((s) => /^[A-Za-z0-9_-]+$/.test(s)).map((s) => `[data-annex="${s}"]`)];
  return sel.length ? `${sel.join(",")}{opacity:${FADED_OPACITY};transition:opacity .6s ease}` : "";
}
export const FADED_OPACITY = 0.4;
