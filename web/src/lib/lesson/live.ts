// Live generation (S08h): the lesson screen reads the server-sent events of POST
// /generation/lecon (app/generation/progressive.py) and plays the steps as they come.
// Events: `wait` (place in the queue), `header`, `step` (a validated step), `plan` (a step
// removed after its last repair), `end` (valide | partiel | echec).
import { filModeOf } from "./modes";
import { examLessonOf, type ExamLesson } from "@/lib/examen/exam";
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
  level: string; // S13i: no field on the form any more: empty, the model finds it
  stops: "guide" | "explique";
  deroule: "interactif" | "expose"; // S08k2: lesson « au fil », stops and questions or not
  lecture?: string; // S09: a photo / PDF read by the API (POST /entree/lire), instead of `statement`
  exercice?: number; // S09: the exercise chosen in it (several found)
  figure?: "sans" | "ajoutee"; // S13k2: a figure the statement refers to: « Continuer sans », or sent since
  exam?: ExamLesson; // E1: a board of the page « Mon examen » (a notion, or the mock exam)
}

/** The query of `/lecon/nouvelle` for a request (the form, S08j). */
export function liveQuery(req: LiveRequest): string {
  const q = new URLSearchParams(req.lecture ? { lecture: req.lecture } : { enonce: req.statement.trim() });
  if (req.lecture && req.statement.trim()) q.set("demande", req.statement.trim().slice(0, 2000)); // D1: typed with the document
  q.set("mode", req.mode);
  if (req.level.trim()) q.set("niveau", req.level.trim()); // S13i: none: found by the model
  if (req.lecture && req.exercice !== undefined) q.set("exercice", String(req.exercice));
  if (req.lecture && req.figure) q.set("figure", req.figure);
  if (req.mode === "exercise") q.set("arrets", req.stops);
  if (req.deroule === "expose") q.set("deroule", "expose");
  if (req.exam) {
    q.set("examen", req.exam.id);
    q.set("rang", String(req.exam.rank));
    if (req.exam.subject) q.set("sujet", req.exam.subject);
    for (const n of req.exam.notions) q.append("n", n);
  }
  return q.toString();
}

/** S13zg: the address of the lesson of the exercise `index` of the document read (after the
 * card « J'ai trouvé N exercices », the card of a missing figure, « exercice suivant »). The
 * developer mode (`?dev=1` in `search`, the address of the page) is kept at each new start. */
export function exerciseUrl(req: LiveRequest, index: number, figure: "sans" | "ajoutee" | undefined, search: string): string {
  const dev = new URLSearchParams(search).get("dev") === "1" ? "&dev=1" : "";
  return `/lecon/nouvelle?${liveQuery({ ...req, exercice: index, figure })}${dev}`;
}

const MODES = ["exercise", "notion", "exam"] as const;

/** `/lecon/nouvelle?enonce=…&mode=notion&niveau=L1&arrets=guide` -> the request (or null). */
export function liveRequest(params: URLSearchParams): LiveRequest | null {
  // D1: with a document, what the student typed with it (« c'est quoi le bagging ? »)
  const statement = (params.get("enonce") ?? params.get("demande") ?? "").trim();
  const lecture = (params.get("lecture") ?? "").trim();
  const reading = /^[A-Za-z0-9]{1,24}$/.test(lecture);
  if (!statement && !reading) return null;
  const mode = params.get("mode") ?? "exercise";
  const ex = Number(params.get("exercice") ?? "");
  const exam = examLessonOf(params); // E1
  return {
    ...(exam ? { exam } : {}),
    ...(reading ? { lecture } : {}),
    ...(reading && params.get("exercice") !== null && Number.isInteger(ex) && ex >= 0 && ex < 20 ? { exercice: ex } : {}),
    ...(reading && (params.get("figure") === "sans" || params.get("figure") === "ajoutee") ? { figure: params.get("figure") as "sans" | "ajoutee" } : {}),
    statement: statement.slice(0, 20000),
    mode: (MODES as readonly string[]).includes(mode) ? (mode as LiveRequest["mode"]) : "exercise",
    level: (params.get("niveau") ?? "").slice(0, 40), // S13i: empty: found by the model
    stops: params.get("arrets") === "guide" ? "guide" : "explique",
    deroule: filModeOf(params.get("deroule")), // A1: « ecoute » too (our name)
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
  if (reason === "lecture") return READ_FAILED; // S09
  return "Le tuteur n'a pas réussi à écrire cette leçon. Réessaie dans un moment.";
}

export const READ_FAILED = "Je n'ai pas réussi à lire ce document. Essaie une photo plus nette, ou tape l'énoncé.";

export const START_FAILED = "Le tuteur n'a pas pu démarrer la leçon. Réessaie.";

/** S11h: the message of an error met when a lesson starts. An error of the API (`erreur 500`)
 * or of the network (a fetch that fails) is said plainly, never a wait without end. */
export function startErrorText(message: string, known: Record<string, string> = {}): string {
  if (known[message]) return known[message];
  if (message === "busy") return failureText("busy");
  return START_FAILED;
}

// --- S11g: a pause that holds ------------------------------------------------------------------

export const FOLLOW_TRIES = 5; // reconnections in a row before giving up
export const FOLLOW_WAIT_MS = 1000; // first wait before a reconnection (doubled each time)

/** The events of the start of a lesson « au fil », followed to their end: when the stream is
 * cut before `end` (pause, proxy, network), the same session is followed again from the event
 * reached (`again(id, n)`: GET …/flux?depuis=n). The lesson is never asked again: a cut stream
 * costs nothing. Throws after FOLLOW_TRIES failed reconnections in a row. */
export async function* followStart(
  first: () => Promise<Response>,
  again: (id: string, since: number) => Promise<Response>,
  opts: { tries?: number; waitMs?: number; sleep?: (ms: number) => Promise<void>; since?: number; id?: string } = {},
): AsyncGenerator<LiveEvent> {
  const tries = opts.tries ?? FOLLOW_TRIES;
  const sleep = opts.sleep ?? ((ms: number) => new Promise<void>((r) => setTimeout(r, ms)));
  let id = opts.id ?? "";
  let seen = opts.since ?? 0;
  let failed = 0;
  let res: Response | null = id ? null : await first();
  for (;;) {
    if (!res) {
      try {
        res = await again(id, seen);
      } catch {
        res = null;
      }
    }
    if (res && res.status === 404) throw new Error("expired");
    if (res && !res.ok && !id) {
      // B0b: a start refused by the guards (no minutes, no account, Gribou rests, too many)
      const code = await res.clone().json().then((b: { code?: unknown }) => String(b?.code ?? "")).catch(() => "");
      if (["compte", "solde", "repos", "base"].includes(code)) throw new Error(`garde-${code}`);
      if (res.status === 429) throw new Error("garde-trop");
      throw new Error(res.status === 409 ? "busy" : `erreur ${res.status}`);
    }
    let ended = false;
    if (res?.ok && res.body) {
      try {
        for await (const ev of readEvents(res.body)) {
          // R8: `attente` (the server still works) is never kept by the API: not counted
          if ((ev as { type: string }).type !== "attente") seen += 1;
          failed = 0;
          if ((ev as { type: string }).type === "session") id = String((ev as { id?: unknown }).id ?? id);
          yield ev;
          if (ev.type === "end") ended = true;
        }
      } catch {
        // cut in the middle: followed again below
      }
    }
    if (ended) return;
    if (!id || ++failed > tries) throw new Error("cut");
    await sleep((opts.waitMs ?? FOLLOW_WAIT_MS) * 2 ** (failed - 1));
    res = null;
  }
}

/** The lesson a page loaded again takes up (`?session=` of the URL), or "". */
export function liveSession(params: URLSearchParams): string {
  const id = (params.get("session") ?? "").trim();
  return /^[A-Za-z0-9_-]{1,40}$/.test(id) ? id : "";
}

/** What a lesson « au fil » keeps in the browser for a page loaded again: the student's events
 * and the steps whose solution was not shown (the position is kept by the player). */
export interface LiveKept {
  events: { step: string; kind: string; text?: string; correct?: boolean | null }[];
  hidden: string[];
}

export const LIVE_KEPT_PREFIX = "griboard.fil.";

export function loadKept(storage: Pick<Storage, "getItem">, id: string): LiveKept {
  try {
    const raw = JSON.parse(storage.getItem(LIVE_KEPT_PREFIX + id) ?? "null") as Partial<LiveKept> | null;
    return {
      events: Array.isArray(raw?.events) ? raw.events.filter((e) => e && typeof e.step === "string" && typeof e.kind === "string") : [],
      hidden: Array.isArray(raw?.hidden) ? raw.hidden.filter((h): h is string => typeof h === "string") : [],
    };
  } catch {
    return { events: [], hidden: [] };
  }
}

export function saveKept(storage: Pick<Storage, "setItem">, id: string, kept: LiveKept): void {
  try {
    storage.setItem(LIVE_KEPT_PREFIX + id, JSON.stringify(kept));
  } catch {
    // storage refused: a page loaded again forgets the answers
  }
}

// --- S09: a photo or PDF of the exercise -----------------------------------------------------

/** Accepted by POST /entree/lire (the API checks the content, not the name). */
export const FILE_ACCEPT =
  "image/jpeg,image/png,image/webp,image/heic,image/heif,.heic,.heif,application/pdf,.pdf," +
  ".docx,.pptx,.txt,.md,text/plain,text/markdown," + // S10: Word, slides, text
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document," +
  "application/vnd.openxmlformats-officedocument.presentationml.presentation";
export const FILE_MAX_MB = 20; // ENTREE_TAILLE_MAX_MO (the API has the last word)

/** An exercise found in a document (event `choix` of /generation/fil). */
export interface FoundExercise {
  index: number;
  title: string;
  start: string; // the beginning of its statement
  number?: string; // D1: its number in the document (« 6 » of « Exercice 6 »)
}

/** The document read, shown during the lesson (event `lecture`). */
export interface LessonSource {
  title: string;
  thumbnail: string; // URL of the thumbnail ("" : none)
  doubt?: boolean;
  kind?: string; // S10: "pdf", "docx", "pptx", "texte", "web", "video"…
  name?: string; // the file name, the title of the page or the video
  url?: string; // a web page or a video
  minutes?: number; // a video: minutes of the student's time counted
  exercises?: number; // S13k: exercises found in the document (0: a lesson on its notion)
  next?: { index: number; title: string } | null; // S13k: the exercise after this lesson
  note?: string; // S13k: a long PDF: pages read as text only
  pages?: string[]; // D1: the pages of the exercise (the pin opens them in large)
  notions?: string[]; // D1: the other notions of the course (end card of a notion lesson)
}

/** S13k: the exercise after this lesson in the document read (event `lecture`), or null. */
export function nextExercise(ev: Record<string, unknown>): { index: number; title: string } | null {
  const next = ev.suivant as { index?: unknown; title?: unknown } | null | undefined;
  if (!next || typeof next.index !== "number" || !Number.isInteger(next.index) || next.index < 1) return null;
  return { index: next.index, title: typeof next.title === "string" ? next.title : "" };
}

export type UploadResult = { id: string } | { error: string; code: string };

const UPLOAD_FAILED = "Le document n'a pas pu être envoyé. Réessaie.";

async function answer(res: Response): Promise<UploadResult> {
  const out = (await res.json().catch(() => ({}))) as { id?: unknown; detail?: unknown };
  if (res.ok && typeof out.id === "string") return { id: out.id };
  const detail = out.detail as { message?: unknown; code?: unknown } | string | undefined;
  if (detail && typeof detail === "object" && typeof detail.message === "string") {
    return { error: detail.message, code: String(detail.code ?? "") };
  }
  return { error: typeof detail === "string" ? detail : UPLOAD_FAILED, code: String(res.status) };
}

// --- S10: a link (web page or YouTube video) or a pasted text; S10b: any link -----------------

const YOUTUBE = /^https?:\/\/([a-z0-9-]+\.)?(youtube\.com|youtu\.be|youtube-nocookie\.com)\//i;

/** "video" for a YouTube link, "web" for another http(s) link, "" otherwise. */
export function linkKind(link: string): "video" | "web" | "" {
  const text = link.trim();
  if (!/^https?:\/\/[^\s]+$/i.test(text)) return "";
  return YOUTUBE.test(text) ? "video" : "web";
}

/** S10b: what a link aims at, as the server recognised it. */
export type LinkTarget = "youtube" | "video" | "audio" | "document" | "page";

/** What a link is and will count, before it is launched (POST /entree/lien/info). */
export interface LinkInfo {
  id: string;
  url: string;
  title: string;
  duration_s: number | null;
  cached: boolean;
  counted_minutes: number;
  needs_extract: boolean;
  kind?: LinkTarget; // absent: a YouTube video (S10)
}

export type LinkInfoResult = LinkInfo | { error: string; code: string };

export async function linkInfo(link: string, fetcher: typeof fetch = fetch): Promise<LinkInfoResult> {
  try {
    const res = await fetcher("/api/entree/lien/info", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ lien: link.trim() }),
    });
    if (res.ok) return (await res.json()) as LinkInfo;
    const out = await answer(res);
    return "error" in out ? out : { error: UPLOAD_FAILED, code: String(res.status) };
  } catch {
    return { error: UPLOAD_FAILED, code: "reseau" };
  }
}

/** A video (YouTube, or a video or audio file): it counts time and is read by Gemini. */
export function isVideo(info: LinkInfo): boolean {
  return !info.kind || info.kind === "youtube" || info.kind === "video" || info.kind === "audio";
}

/** « 🎬 La dérivée », « 📄 Document : td.pdf »…: what the server recognised. */
export function linkLabel(info: LinkInfo): string {
  switch (info.kind ?? "youtube") {
    case "youtube": return `🎬 ${info.title || "Vidéo YouTube"}`;
    case "video": return `🎬 Fichier vidéo${info.title ? ` : ${info.title}` : ""}`;
    case "audio": return `🎧 Fichier audio${info.title ? ` : ${info.title}` : ""}`;
    case "document": return `📄 Document${info.title ? ` : ${info.title}` : ""}`;
    default: return "🌐 Page web";
  }
}

/** S10b, a flat time per link: « Cette vidéo comptera 5 min de ton temps. », nothing for a
 * text (0 min). */
export function videoCountText(info: LinkInfo): string {
  if (!isVideo(info)) return info.counted_minutes ? `Ce lien comptera ${info.counted_minutes} min de ton temps.` : "";
  const what = info.kind === "audio" ? "Ce fichier audio" : "Cette vidéo";
  if (info.cached) return `${what} a déjà été lu${info.kind === "audio" ? "" : "e"} : ne compte rien sur ton temps.`;
  return `${what} comptera ${info.counted_minutes} min de ton temps.`;
}

export function clockText(seconds: number): string {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = Math.floor(seconds % 60);
  const mm = h ? String(m).padStart(2, "0") : String(m);
  return `${h ? `${h}:` : ""}${mm}:${String(s).padStart(2, "0")}`;
}

/** A web page or a video to read (POST /entree/lien); the reading goes on while the lesson
 * opens. A page that cannot be opened answers at once, with « colle le texte ». */
export async function sendLink(
  link: string,
  extract: { debut?: string; fin?: string } = {},
  fetcher: typeof fetch = fetch,
): Promise<UploadResult> {
  try {
    const res = await fetcher("/api/entree/lien", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ lien: link.trim(), attendre: false, debut: extract.debut ?? "", fin: extract.fin ?? "" }),
    });
    return await answer(res);
  } catch {
    return { error: UPLOAD_FAILED, code: "reseau" };
  }
}

/** A pasted text (a page or a transcription we could not open) read as a document. */
export async function sendText(text: string, fetcher: typeof fetch = fetch): Promise<UploadResult> {
  const form = new FormData();
  form.append("texte", text);
  form.append("attendre", "false");
  try {
    return await answer(await fetcher("/api/entree/lire", { method: "POST", body: form }));
  } catch {
    return { error: UPLOAD_FAILED, code: "reseau" };
  }
}

/** Sends a photo / PDF to read; the reading goes on while the lesson opens (`attendre=false`).
 * The errors (size, pages, format) come back at once, in French. */
export async function uploadFile(file: File, pages = "", fetcher: typeof fetch = fetch, demande = "", exam = false): Promise<UploadResult> {
  if (file.size > FILE_MAX_MB * 1024 * 1024) {
    return { error: `Ce fichier dépasse ${FILE_MAX_MB} Mo. Choisis les pages de ton exercice.`, code: "taille" };
  }
  const form = new FormData();
  form.append("fichier", file, file.name || "document");
  form.append("attendre", "false");
  if (pages.trim()) form.append("pages", pages.trim());
  if (exam) form.append("examen", "true"); // E1: the course of a page « Mon examen »: nothing read yet
  else if (demande.trim()) form.append("demande", demande.trim().slice(0, 2000)); // D1: a long course read in parts
  try {
    return await answer(await fetcher("/api/entree/lire", { method: "POST", body: form }));
  } catch {
    return { error: UPLOAD_FAILED, code: "reseau" };
  }
}

/** S13k2: the statement refers to a figure that is not in the document (event `figure` of
 * /generation/fil): the lesson waits for the student's choice, nothing is written yet. */
export interface MissingFigure {
  exercice: number;
  figures: string[];
  message: string; // said by the tutor and shown on the card
  voiceUrl: string | null;
}

export function missingFigure(ev: Record<string, unknown>): MissingFigure {
  const voice = ev.voice as { url?: unknown } | null | undefined;
  return {
    exercice: typeof ev.exercice === "number" && Number.isInteger(ev.exercice) && ev.exercice >= 0 ? ev.exercice : 0,
    figures: Array.isArray(ev.figures) ? ev.figures.filter((f): f is string => typeof f === "string") : [],
    message: typeof ev.message === "string" && ev.message ? ev.message : "Ton énoncé parle d'une figure que je n'ai pas : envoie-la-moi si tu l'as.",
    voiceUrl: voice && typeof voice.url === "string" ? voice.url : null,
  };
}

/** S13k2: sends the missing figure (a photo): it is read alone and joins the exercise, the
 * rest of the document is not read again. */
export async function uploadFigure(lecture: string, exercice: number, file: File, fetcher: typeof fetch = fetch): Promise<UploadResult> {
  if (file.size > FILE_MAX_MB * 1024 * 1024) return { error: `Cette image dépasse ${FILE_MAX_MB} Mo.`, code: "taille" };
  const form = new FormData();
  form.append("fichier", file, file.name || "figure");
  form.append("exercice", String(exercice));
  try {
    return await answer(await fetcher(`/api/entree/${lecture}/figure`, { method: "POST", body: form }));
  } catch {
    return { error: UPLOAD_FAILED, code: "reseau" };
  }
}

/** S13i: what makes a new lesson: the request in the URL, without the session the loader
 * writes there itself (a page loaded again keeps its lesson). */
export function lessonKey(params: URLSearchParams): string {
  const q = new URLSearchParams(params);
  q.delete("session");
  q.sort();
  return q.toString();
}

/** D1: what a document holds before any lesson starts: the exercises to choose from (found by
 * the code at once, or once read) and the notion the typed request names. Waits for the
 * reading (GET /entree/{id}?attendre=1, a few times); null when it cannot be known. */
export interface DocumentChoice {
  choix: FoundExercise[];
  notion: string;
}

export async function documentChoice(lecture: string, fetcher: typeof fetch = fetch, tries = 9): Promise<DocumentChoice | null> {
  for (let i = 0; i < tries; i++) {
    let body: Record<string, unknown> | null;
    try {
      const res = await fetcher(`/api/entree/${encodeURIComponent(lecture)}?attendre=1`);
      if (!res.ok) return null;
      body = (await res.json()) as Record<string, unknown>;
    } catch {
      return null;
    }
    if (!body || body.status === "echec") return null;
    // R6 (point 47): a notion named by the typed request: never a choice, no wait for the reading
    if (body.status === "en_cours" && !(typeof body.notion === "string" && body.notion)) continue;
    const raw = Array.isArray(body.choix) ? (body.choix as Record<string, unknown>[]) : [];
    const choix = raw
      .filter((c) => typeof c.index === "number" && typeof c.title === "string")
      .map((c) => ({ index: c.index as number, title: c.title as string, start: typeof c.start === "string" ? c.start : "", number: typeof c.number === "string" ? c.number : "" }));
    return { choix, notion: typeof body.notion === "string" ? body.notion : "" };
  }
  return null;
}

/** D1: the lesson on another notion of the same course (end card « Une autre notion du
 * cours ? »): same document, the notion asked as the student would type it. */
export function notionUrl(req: LiveRequest, notion: string, search: string): string {
  const dev = new URLSearchParams(search).get("dev") === "1" ? "&dev=1" : "";
  const next: LiveRequest = { ...req, mode: "notion", statement: `C'est quoi ${notion} ?`, exercice: undefined, figure: undefined };
  return `/lecon/nouvelle?${liveQuery(next)}${dev}`;
}

const NOTION_STOP = new Set([
  "c", "est", "quoi", "qu", "que", "ce", "le", "la", "les", "l", "un", "une", "des", "de", "du", "d",
  "explique", "expliquer", "moi", "plutot", "the", "what", "is", "a", "an", "of", "et", "and", "en",
  "idee", "notion", "principe", "dans", "cours", "ce",
]);
/** The words of a notion or a request, without accents, plurals nor small words. */
function notionWords(text: string): string[] {
  return text
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .toLowerCase()
    .split(/[^a-z0-9]+/)
    .filter((w) => w && !NOTION_STOP.has(w))
    .map((w) => (w.length > 3 ? w.replace(/s$/, "") : w));
}

/** R4 (night test, point 41): the notions of the end card, without those the lesson already
 * covered: the request of the start and each title the board took (another notion asked
 * during the lesson). A notion « Forêts aléatoires (random forests) » is looked at under each
 * of its names; it is taken when all the words of a name are in a subject covered, or the
 * other way round. */
export function otherNotions(notions: readonly string[], covered: readonly string[]): string[] {
  const done = covered.map(notionWords).filter((w) => w.length);
  const names = (n: string) => [n, ...Array.from(n.matchAll(/\(([^)]+)\)/g), (m) => m[1]), n.replace(/\([^)]*\)/g, "")];
  const taken = (n: string) =>
    names(n).some((name) => {
      const words = notionWords(name);
      if (!words.length) return false;
      return done.some((d) => words.every((w) => d.includes(w)) || d.every((w) => words.includes(w)));
    });
  return notions.filter((n) => !taken(n));
}
