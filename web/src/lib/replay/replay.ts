// B2 (DECISIONS 11/12 03 h 10): the replay of a board, shared by a public link and played
// again with its voice, without any call (api/app/replay.py). Pure helpers (Vitest) and the
// calls to the API:
// - `shareBody`: what the browser sends when the student shares (its copy of the lesson, the
//   questions it asked only when « Inclure mes questions » is ticked, the preview);
// - `readReplay`: the answer of GET /api/replay/<token> read with care (voices as the player
//   wants them);
// - `questionBefore`: the student's question shown when the step that answers it starts.
import { apiPath, readJson } from "@/lib/api";
import { writeInit } from "@/lib/compte/account";
import type { KeptLesson } from "@/lib/lesson/revisit";
import { readRhythm, readStepVoice, stepSig, type Pauses, type Rhythm, type StepVoice } from "@/lib/lesson/voice";

export interface ReplayQuestion {
  after: string; // the step it was asked at
  text: string;
}

export interface ReplayLink {
  token: string;
  lien: string; // /replay/<token>
  questions: boolean;
  apercu: boolean;
}

export interface Replay {
  title: string;
  lesson: KeptLesson;
  fil: { ancres?: Record<string, string>; pages?: Record<string, string> } | null;
  voices: Map<string, StepVoice | "none">;
  questions: ReplayQuestion[];
  pause?: number;
  stepPause?: number;
  pauses?: Pauses;
  preview: string | null;
}

/** The events a lesson keeps (lib/lesson/live.ts `LiveKept`) that are the student's questions. */
export function questionsOf(events: readonly { step: string; kind: string; text?: string }[]): ReplayQuestion[] {
  return events
    .filter((e) => (e.kind === "question" || e.kind === "intervention") && typeof e.text === "string" && e.text.trim())
    .map((e) => ({ after: e.step, text: e.text!.trim().slice(0, 300) }))
    .slice(0, 40);
}

export interface ShareOptions {
  withQuestions: boolean;
  questions: ReplayQuestion[];
  voice?: string;
  tutor?: string;
  preview?: string; // a JPEG in base64 (no « data: » prefix needed)
  fil?: KeptLesson["fil"];
}

/** The body of POST /api/tableaux/<id>/replay: the questions leave the browser only when the
 * box is ticked; never the statement, the document or the first name (the API takes it out of
 * the texts too). */
export function shareBody(lesson: KeptLesson, opts: ShareOptions): Record<string, unknown> {
  const body: Record<string, unknown> = {
    lecon: { header: lesson.header, steps: lesson.steps },
    inclure_questions: opts.withQuestions,
    questions: opts.withQuestions ? opts.questions : [],
  };
  const fil = opts.fil ?? lesson.fil;
  if (fil && (fil.ancres || fil.pages)) body.fil = fil;
  if (opts.voice) body.voix = opts.voice;
  if (opts.tutor) body.tuteur = opts.tutor;
  if (opts.preview) body.apercu = opts.preview;
  return body;
}

/** The public address of a replay. */
export function replayUrl(origin: string, token: string): string {
  return `${origin.replace(/\/+$/, "")}/replay/${encodeURIComponent(token)}`;
}

const strMap = (raw: unknown): Record<string, string> | undefined => {
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return undefined;
  const out: Record<string, string> = {};
  for (const [k, v] of Object.entries(raw)) if (typeof v === "string") out[k] = v;
  return Object.keys(out).length ? out : undefined;
};
const num = (v: unknown) => (typeof v === "number" && Number.isFinite(v) && v >= 0 ? v : undefined);

/** GET /api/replay/<token> as the page plays it; null when it cannot be played. */
export function readReplay(raw: unknown): Replay | null {
  const b = (raw ?? {}) as Record<string, unknown>;
  const sc = (b.scenario ?? {}) as { header?: unknown; steps?: unknown };
  const header = sc.header as KeptLesson["header"] | undefined;
  if (!header || typeof header !== "object" || !Array.isArray((header as { plan?: unknown }).plan)) return null;
  if (!Array.isArray(sc.steps) || !sc.steps.length) return null;
  const steps = sc.steps as KeptLesson["steps"];
  const voices = new Map<string, StepVoice | "none">();
  const rawVoices = (b.voices ?? {}) as Record<string, unknown>;
  for (const step of steps) {
    const v = rawVoices[step.id];
    voices.set(step.id, v && typeof v === "object" ? readStepVoice({ type: "voice", ...(v as object) }, stepSig(step)) : "none");
  }
  const f = (b.fil ?? null) as Record<string, unknown> | null;
  const ancres = strMap(f?.ancres);
  const pages = strMap(f?.pages);
  const questions = Array.isArray(b.questions)
    ? (b.questions as unknown[]).flatMap((q) => {
      const x = q as Partial<ReplayQuestion> | null;
      return x && typeof x.after === "string" && typeof x.text === "string" && x.text.trim() ? [{ after: x.after, text: x.text.trim() }] : [];
    })
    : [];
  const p = (b.pauses ?? {}) as Record<string, unknown>;
  const linked = num(p.linked), definition = num(p.definition), before = num(p.before);
  const pauses: Pauses | undefined = linked !== undefined && definition !== undefined && before !== undefined
    ? { linked, definition, before, ...(b.rhythm ? { rhythm: readRhythm(b.rhythm) as Rhythm } : {}) }
    : undefined;
  return {
    title: typeof b.titre === "string" && b.titre.trim() ? b.titre.trim() : String((header as { title?: unknown }).title ?? ""),
    lesson: { header, steps },
    fil: ancres || pages ? { ...(ancres ? { ancres } : {}), ...(pages ? { pages } : {}) } : null,
    voices,
    questions,
    pause: num(p.pause),
    stepPause: num(p.step_pause),
    pauses,
    preview: typeof b.apercu === "string" && b.apercu.startsWith("/api/replay/") ? b.apercu : null,
  };
}

/** The question shown when `stepId` starts: the ones asked at the step just before it in the
 * board (the step that answers them comes right after). */
export function questionBefore(questions: readonly ReplayQuestion[], stepIds: readonly string[], stepId: string): ReplayQuestion[] {
  const i = stepIds.indexOf(stepId);
  if (i <= 0 || !/^q\d+$/.test(stepId)) return [];
  return questions.filter((q) => q.after === stepIds[i - 1]);
}

/** The questions never shown by a step (asked at a step not followed by an answer step): shown
 * when that step starts. */
export function questionsAt(questions: readonly ReplayQuestion[], stepIds: readonly string[], stepId: string): ReplayQuestion[] {
  const answered = new Set(stepIds.filter((id, i) => i > 0 && /^q\d+$/.test(id)).map((id) => stepIds[stepIds.indexOf(id) - 1]));
  return [...questionBefore(questions, stepIds, stepId), ...questions.filter((q) => q.after === stepId && !answered.has(stepId))];
}

// --- the calls --------------------------------------------------------------------------------

export async function shareReplay(boardId: string, body: Record<string, unknown>, fetcher: typeof fetch = fetch): Promise<ReplayLink | { error: string }> {
  try {
    const res = await fetcher(apiPath(`tableaux/${encodeURIComponent(boardId)}/replay`), writeInit("POST", body));
    const out = await readJson(res);
    if (res.ok && out && typeof out.token === "string") return out as ReplayLink;
    if (res.status === 401) return { error: "Connecte-toi pour partager ton tableau." };
    return { error: (out && typeof out.detail === "string" && out.detail) || "Le lien n'a pas pu être créé : réessaie." };
  } catch {
    return { error: "Le lien n'a pas pu être créé : réessaie." };
  }
}

export async function stopReplay(boardId: string, fetcher: typeof fetch = fetch): Promise<boolean> {
  try {
    const res = await fetcher(apiPath(`tableaux/${encodeURIComponent(boardId)}/replay`), writeInit("DELETE"));
    return res.ok;
  } catch {
    return false;
  }
}

export async function myReplays(fetcher: typeof fetch = fetch): Promise<Record<string, ReplayLink>> {
  try {
    const res = await fetcher(apiPath("tableaux/replays"), { credentials: "same-origin", cache: "no-store" });
    const out = res.ok ? await readJson(res) : null;
    return out && typeof out.replays === "object" && out.replays ? out.replays : {};
  } catch {
    return {};
  }
}
