// E1: the page « Mon examen »: the important notions of a course (or of a chapter), one board
// per notion written only when it is opened, and a mock exam on the board. The page is a board
// of « Mes tableaux » (mode `exam`, filter « Examens »): everything it keeps (its notions, the
// state of each, the lesson of each) is in the board's query, kept like any board (the server
// once signed in, the browser otherwise). Nothing of a lesson's content is kept here.
import { apiPath } from "@/lib/api";
import { writeInit } from "@/lib/compte/account";
import { withTerms } from "@/lib/compte/terms";
import { EXAM_QUERY, MAX_QUERY, MAX_TITLE, type SavedBoard } from "@/lib/tableaux/store";
import { guessSubject } from "@/lib/tableaux/subject";

/** `-` not opened, `e` in progress (opened), `v` seen (back on the page). */
export type NotionState = "-" | "e" | "v";
export const MOCK = "blanc";
export type Rank = number | typeof MOCK;

export interface ExamPage {
  id: string;
  title: string;
  /** The course sent (POST /entree/lire); none: the notions of the chapter. */
  lecture?: string;
  notions: string[];
  /** One per notion, then the mock exam. */
  states: NotionState[];
  /** The lesson of each (same order), "" when never opened. */
  sessions: string[];
  date: string;
}

export const MAX_NOTIONS = 10;
export const NOTION_CHARS = 80;
const ID = /^[A-Za-z0-9_-]{1,40}$/;
const SESSION = /^[A-Za-z0-9_-]{1,40}$/;

export const STATE_LABELS: Record<NotionState, string> = { "-": "Pas ouverte", e: "En cours", v: "Vue" };

function slots(page: Pick<ExamPage, "notions">): number {
  return page.notions.length + 1;
}

function fill<T>(values: readonly T[], n: number, empty: T): T[] {
  return Array.from({ length: n }, (_, i) => values[i] ?? empty);
}

/** A new page, from the answer of POST /examen. */
export function newExam(raw: unknown, now: Date = new Date()): ExamPage | null {
  const r = (raw ?? {}) as Record<string, unknown>;
  const id = typeof r.id === "string" && ID.test(r.id) ? r.id : "";
  const notions = (Array.isArray(r.notions) ? r.notions : [])
    .filter((n): n is string => typeof n === "string" && !!n.trim())
    .map((n) => n.trim().slice(0, NOTION_CHARS))
    .slice(0, MAX_NOTIONS);
  if (!id || !notions.length) return null;
  const title = typeof r.titre === "string" && r.titre.trim() ? r.titre.trim() : "Mon cours";
  const lecture = typeof r.lecture === "string" && /^[A-Za-z0-9]{1,24}$/.test(r.lecture) ? r.lecture : undefined;
  return {
    id,
    title: title.slice(0, MAX_TITLE),
    ...(lecture ? { lecture } : {}),
    notions,
    states: fill([], notions.length + 1, "-" as NotionState),
    sessions: fill([], notions.length + 1, ""),
    date: now.toISOString(),
  };
}

/** The query kept in the board (`examen=1&…`), shortened to MAX_QUERY: the lessons first,
 * then the notions' names. */
export function examQuery(page: ExamPage): string {
  const build = (notions: string[], sessions: boolean): string => {
    const q = new URLSearchParams(EXAM_QUERY);
    if (page.lecture) q.set("lecture", page.lecture);
    q.set("t", page.title);
    for (const n of notions) q.append("n", n);
    q.set("e", fill(page.states, slots(page), "-").join(""));
    if (sessions) q.set("s", fill(page.sessions, slots(page), "").join("."));
    return q.toString();
  };
  let out = build(page.notions, true);
  if (out.length <= MAX_QUERY) return out;
  out = build(page.notions, false);
  for (let cut = 60; out.length > MAX_QUERY && cut >= 10; cut -= 10) {
    out = build(page.notions.map((n) => n.slice(0, cut)), false);
  }
  return out;
}

export function isExamQuery(query: string): boolean {
  return query === EXAM_QUERY || query.startsWith(`${EXAM_QUERY}&`);
}

/** The page kept in a board, or null when the board is not a page « Mon examen ». */
export function examOf(board: Pick<SavedBoard, "id" | "query" | "date" | "title">): ExamPage | null {
  if (!isExamQuery(board.query)) return null;
  const q = new URLSearchParams(board.query);
  const notions = q.getAll("n").filter((n) => n.trim()).slice(0, MAX_NOTIONS);
  if (!notions.length) return null;
  const n = notions.length + 1;
  const states = fill([...(q.get("e") ?? "")].map((c) => (c === "e" || c === "v" ? c : "-") as NotionState), n, "-");
  const sessions = fill((q.get("s") ?? "").split(".").map((s) => (SESSION.test(s) ? s : "")), n, "");
  const lecture = q.get("lecture") ?? "";
  return {
    id: board.id,
    title: (q.get("t") ?? "").trim() || board.title,
    ...(/^[A-Za-z0-9]{1,24}$/.test(lecture) ? { lecture } : {}),
    notions,
    states,
    sessions,
    date: board.date,
  };
}

/** The board of « Mes tableaux » for this page: done once every notion and the mock exam
 * are seen. */
export function examBoard(page: ExamPage): SavedBoard {
  const done = fill(page.states, slots(page), "-").every((s) => s === "v");
  return {
    id: page.id,
    title: `Mon examen : ${page.title}`.slice(0, MAX_TITLE),
    mode: "exam",
    subject: guessSubject({ title: `${page.title} ${page.notions.join(" ")}` }),
    date: page.date,
    state: done ? "terminee" : "en_cours",
    query: examQuery(page),
  };
}

export function rankIndex(page: Pick<ExamPage, "notions">, rank: Rank): number {
  return rank === MOCK ? page.notions.length : rank;
}

/** The page with the state (and the lesson) of a notion changed; a notion seen stays seen
 * when it is opened again. */
export function withNotion(page: ExamPage, rank: Rank, state: NotionState, session = ""): ExamPage {
  const i = rankIndex(page, rank);
  if (i < 0 || i >= slots(page)) return page;
  const states = fill(page.states, slots(page), "-");
  const sessions = fill(page.sessions, slots(page), "");
  states[i] = states[i] === "v" && state === "e" ? "v" : state;
  if (session && SESSION.test(session)) sessions[i] = session;
  return { ...page, states, sessions };
}

export function examHref(id: string): string {
  return `/examen?id=${encodeURIComponent(id)}`;
}

export const MOCK_TITLE = "Examen blanc";

/** The address of a notion's board (or of the mock exam). `gone`: the course is no longer on
 * the API: the board follows the curriculum, without it. A lesson already written is taken up
 * (`session`), never written again. */
export function boardUrl(page: ExamPage, rank: Rank, gone = false): string {
  const i = rankIndex(page, rank);
  const name = rank === MOCK ? MOCK_TITLE : page.notions[i] ?? "";
  const q = new URLSearchParams();
  if (page.lecture && !gone) {
    q.set("lecture", page.lecture);
    q.set("demande", name);
  } else {
    q.set("enonce", name);
  }
  q.set("mode", "notion");
  q.set("examen", page.id);
  q.set("rang", String(rank));
  q.set("sujet", page.title);
  // R10 (feedback 68): a notion's board knows the page's notions too (another one asked
  // during its lesson opens its own board of the page)
  for (const n of page.notions) q.append("n", n);
  const session = page.sessions[i];
  if (session && page.states[i] !== "-") q.set("session", session);
  return `/lecon/nouvelle?${q.toString()}`;
}

/** The board of a page « Mon examen » a lesson belongs to (`?examen=…&rang=…`), or null. */
export interface ExamLesson {
  id: string;
  rank: Rank;
  subject: string;
  notions: string[];
}

export function examLessonOf(params: URLSearchParams): ExamLesson | null {
  const id = params.get("examen") ?? "";
  const raw = params.get("rang") ?? "";
  if (!ID.test(id)) return null;
  const n = Number(raw);
  const rank: Rank | null = raw === MOCK ? MOCK : raw !== "" && Number.isInteger(n) && n >= 0 && n < MAX_NOTIONS ? n : null;
  if (rank === null) return null;
  return {
    id,
    rank,
    subject: (params.get("sujet") ?? "").slice(0, 200),
    notions: params.getAll("n").map((x) => x.slice(0, NOTION_CHARS)).slice(0, MAX_NOTIONS),
  };
}

/** What POST /generation/fil gets for a board of the page. */
export function examBody(lesson: ExamLesson | null): Record<string, unknown> {
  if (!lesson) return {};
  return {
    examen: lesson.rank === MOCK ? "blanc" : "notion",
    sujet: lesson.subject || undefined,
    ...(lesson.rank === MOCK || lesson.notions.length ? { notions: lesson.notions } : {}),
  };
}

export type CreateResult = { page: ExamPage } | { error: string };

export const CREATE_FAILED = "Je n'ai pas pu préparer ta page d'examen. Réessaie.";

/** POST /examen: the page, at once (0 or 1 short call on the API). */
export async function createExam(lecture: string, demande: string, fetcher: typeof fetch = fetch): Promise<CreateResult> {
  try {
    const res = await withTerms(() => fetcher(apiPath("examen"), writeInit("POST", { lecture: lecture || undefined, demande: demande.slice(0, 2000) }))); // D3
    const body = (await res.json().catch(() => ({}))) as { detail?: { message?: unknown } | string };
    if (!res.ok) {
      const d = body.detail;
      const message = d && typeof d === "object" && typeof d.message === "string" ? d.message : "";
      return { error: message || (res.status === 404 ? "Ton cours n'est plus disponible : dépose-le à nouveau." : CREATE_FAILED) };
    }
    const page = newExam(body);
    return page ? { page } : { error: CREATE_FAILED };
  } catch {
    return { error: CREATE_FAILED };
  }
}

export type PrepareResult = "ok" | "gone" | "error";

/** E2 (feedback 63): the page opened: the text of each notion's pages is prepared on the API
 * (no model, nothing billed), so that a board opened starts at once. `gone`: the course is no
 * longer on the API (the boards follow the curriculum). */
export async function prepareExam(page: Pick<ExamPage, "lecture" | "notions">, fetcher: typeof fetch = fetch): Promise<PrepareResult> {
  if (!page.lecture) return "error";
  try {
    const res = await withTerms(() => fetcher(apiPath("examen/preparer"), writeInit("POST", { lecture: page.lecture, notions: page.notions.slice(0, MAX_NOTIONS) }))); // D3
    if (res.status === 404) return "gone";
    return res.ok ? "ok" : "error";
  } catch {
    return "error";
  }
}
