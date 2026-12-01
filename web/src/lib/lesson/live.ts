// Live generation (S08h): the lesson screen reads the server-sent events of POST
// /generation/lecon (app/generation/progressive.py) and plays the steps as they come.
// Events: `wait` (place in the queue), `header`, `step` (a validated step), `plan` (a step
// removed after its last repair), `end` (valide | partiel | echec).
import type { Scenario } from "@/lib/scenario/types";

type Header = Scenario["header"];
type Step = Scenario["steps"][number];

export type LiveEvent =
  | { type: "wait"; position: number }
  | { type: "header"; header: Header }
  | { type: "step"; step: Step; fixes?: number }
  | { type: "plan"; plan: Header["plan"]; removed: string }
  | { type: "end"; status: "valide" | "partiel" | "echec"; reason?: string };

export interface LiveState {
  header: Header | null;
  steps: Step[];
  position: number | null; // place in the queue while waiting for a slot
  done: boolean;
  status: "" | "valide" | "partiel" | "echec";
  reason: string;
}

/** Events of the stream, and `retry` (S08j « Réessayer la suite »: a new stream goes on). */
export type LiveAction = LiveEvent | { type: "retry" };

export const LIVE_START: LiveState = { header: null, steps: [], position: null, done: false, status: "", reason: "" };

/** Cuts a buffer of server-sent events into the JSON of complete events and the rest. */
export function parseSse(buffer: string): { events: LiveEvent[]; rest: string } {
  const text = buffer.replace(/\r\n/g, "\n");
  const chunks = text.split("\n\n");
  const rest = chunks.pop() ?? "";
  const events: LiveEvent[] = [];
  for (const chunk of chunks) {
    const data = chunk
      .split("\n")
      .filter((l) => l.startsWith("data:"))
      .map((l) => l.slice(5).replace(/^ /, ""))
      .join("\n");
    if (!data) continue;
    try {
      const ev = JSON.parse(data) as LiveEvent;
      if (ev && typeof ev.type === "string") events.push(ev);
    } catch {
      // a broken event is skipped: the next ones still come
    }
  }
  return { events, rest };
}

export function liveReducer(state: LiveState, ev: LiveAction): LiveState {
  switch (ev.type) {
    case "retry":
      return { ...state, done: false, status: "", reason: "", position: null };
    case "wait":
      return { ...state, position: ev.position };
    case "header":
      return { ...state, header: ev.header, position: null };
    case "step":
      if (state.steps.some((s) => s.id === ev.step.id)) return state;
      return { ...state, steps: [...state.steps, ev.step], position: null };
    case "plan":
      return state.header ? { ...state, header: { ...state.header, plan: ev.plan } } : state;
    case "end":
      return { ...state, done: true, status: ev.status, reason: ev.reason ?? "", position: null };
    default:
      return state;
  }
}

/** The lesson received so far (header and the steps already validated), or null. */
export function partialScenario(state: LiveState): Scenario | null {
  if (!state.header || !state.steps.length) return null;
  return { header: state.header, steps: state.steps } as Scenario;
}

/** Steps of the plan not received (a lesson that stopped early, S08j). */
export function missingSteps(state: LiveState): string[] {
  if (!state.header) return [];
  const got = new Set(state.steps.map((s) => s.id));
  return state.header.plan.map((p) => p.id).filter((id) => !got.has(id));
}

/** The lesson stopped before its end: it ended (not `valide`, or steps missing) with at least
 * one step received; the student may « Réessayer la suite » or « Terminer la leçon ». */
export function stoppedEarly(state: LiveState): boolean {
  return state.done && state.steps.length > 0 && state.reason !== "busy" && missingSteps(state).length > 0;
}

export interface LiveRequest {
  statement: string;
  mode: "exercise" | "notion" | "exam";
  level: string;
  stops: "guide" | "explique";
  deroule: "interactif" | "expose"; // S08k2: lesson « au fil », stops and questions or not
}

/** The query of `/lecon/nouvelle` for a request (the form, S08j). */
export function liveQuery(req: LiveRequest): string {
  const q = new URLSearchParams({ enonce: req.statement.trim(), mode: req.mode, niveau: req.level.trim() || "lycée" });
  if (req.mode === "exercise") q.set("arrets", req.stops);
  if (req.deroule === "expose") q.set("deroule", "expose");
  return q.toString();
}

const MODES = ["exercise", "notion", "exam"] as const;

/** `/lecon/nouvelle?enonce=…&mode=notion&niveau=L1&arrets=guide` -> the request (or null). */
export function liveRequest(params: URLSearchParams): LiveRequest | null {
  const statement = (params.get("enonce") ?? "").trim();
  if (!statement) return null;
  const mode = params.get("mode") ?? "exercise";
  return {
    statement: statement.slice(0, 20000),
    mode: (MODES as readonly string[]).includes(mode) ? (mode as LiveRequest["mode"]) : "exercise",
    level: (params.get("niveau") ?? "lycée").slice(0, 40) || "lycée",
    stops: params.get("arrets") === "guide" ? "guide" : "explique",
    deroule: params.get("deroule") === "expose" ? "expose" : "interactif",
  };
}

/** Reads the event stream of a fetch response, one event at a time. */
export async function* readEvents(body: ReadableStream<Uint8Array>): AsyncGenerator<LiveEvent> {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    buffer += done ? decoder.decode() + "\n\n" : decoder.decode(value, { stream: true });
    const { events, rest } = parseSse(buffer);
    buffer = rest;
    yield* events;
    if (done) return;
  }
}

/** The message shown when a lesson could not be written (end `echec`). */
export function failureText(reason: string): string {
  if (reason === "busy") return "Une leçon est déjà en cours d'écriture pour toi.";
  return "Le tuteur n'a pas réussi à écrire cette leçon. Réessaie dans un moment.";
}
