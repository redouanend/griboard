// E1: the page « Mon examen », B3: a course (« Un cours » on the home page). A course sent (or a
// chapter named) gives a plan in chapters and notions, kept on the API with the account
// (GET /examen/{id}) and changed by the student (rename, move, remove, add a notion by a
// sentence); each notion is « À voir », « En cours » (with « Reprendre ») or « Vue ». One board
// per notion, written only when it is opened, and a mock exam on the board. The page is also a
// board of « Mes tableaux » (mode `exam`, filter « Cours »): its query keeps the notions and
// their states (a page made before B3 is read from there, then kept on the API).
import { apiPath } from "@/lib/api";
import { writeInit } from "@/lib/compte/account";
import { withTerms } from "@/lib/compte/terms";
import { EXAM_QUERY, MAX_QUERY, MAX_TITLE, type SavedBoard } from "@/lib/tableaux/store";
import { guessSubject } from "@/lib/tableaux/subject";

/** `-` to see, `e` in progress (opened), `v` seen (its board finished). */
export type NotionState = "-" | "e" | "v";
export const MOCK = "blanc";
/** A notion's id (`n…`), the mock exam, or the place of a notion in a page made before B3. */
export type Rank = string;

export interface Notion {
  id: string;
  title: string;
  state: NotionState;
  /** Its lesson, "" when never opened. */
  session: string;
}

export interface Chapter {
  id: string;
  title: string;
  notions: Notion[];
}

export interface ExamPage {
  id: string;
  title: string;
  /** The course sent (POST /entree/lire); none: the notions of the chapter. */
  lecture?: string;
  chapters: Chapter[];
  mock: { state: NotionState; session: string };
  /** The notion proposed next (none: all seen, the mock exam then). */
  next: string | null;
  /** The notion whose small exercise is proposed (the 1st question of its recap's quiz). */
  exercise: string | null;
  date: string;
  /** Kept on the API (B3); false: read from « Mes tableaux » only (changes not possible). */
  synced: boolean;
}

export const MAX_NOTIONS = 10; // sent with a lesson (POST /generation/fil) and kept in a board
export const PLAN_NOTIONS = 30; // in a plan
export const NOTION_CHARS = 80;
const ID = /^[A-Za-z0-9_-]{1,40}$/;
const SESSION = /^[A-Za-z0-9_-]{1,40}$/;
const PART = /^[cn]\d{1,4}$/;
const LECTURE = /^[A-Za-z0-9]{1,24}$/;

export const STATE_LABELS: Record<NotionState, string> = { "-": "À voir", e: "En cours", v: "Vue" };

const stateOf = (v: unknown): NotionState => (v === "e" || v === "v" ? v : "-");
const text = (v: unknown, n: number): string => (typeof v === "string" ? v.trim().slice(0, n) : "");

/** Every notion of the plan, in its order. */
export function notionsOf(page: Pick<ExamPage, "chapters">): Notion[] {
  return page.chapters.flatMap((c) => c.notions);
}

export function progress(notions: readonly Notion[]): { seen: number; total: number } {
  return { seen: notions.filter((n) => n.state === "v").length, total: notions.length };
}

/** A course as the API gives it (POST /examen, GET /examen/{id}, a change of its plan). */
export function readSpace(raw: unknown, now: Date = new Date()): ExamPage | null {
  const r = (raw ?? {}) as Record<string, unknown>;
  const id = typeof r.id === "string" && ID.test(r.id) ? r.id : "";
  const chapters: Chapter[] = [];
  let count = 0;
  for (const c of Array.isArray(r.chapitres) ? r.chapitres : []) {
    const ch = (c ?? {}) as Record<string, unknown>;
    if (typeof ch.id !== "string" || !PART.test(ch.id)) continue;
    const notions: Notion[] = [];
    for (const n of Array.isArray(ch.notions) ? ch.notions : []) {
      const x = (n ?? {}) as Record<string, unknown>;
      const title = text(x.titre, NOTION_CHARS);
      if (typeof x.id !== "string" || !PART.test(x.id) || !title || count >= PLAN_NOTIONS) continue;
      count += 1;
      notions.push({ id: x.id, title, state: stateOf(x.etat), session: typeof x.session === "string" && SESSION.test(x.session) ? x.session : "" });
    }
    chapters.push({ id: ch.id, title: text(ch.titre, NOTION_CHARS) || "Le cours", notions });
  }
  if (!id || !count) return null;
  const mock = (r.blanc ?? {}) as Record<string, unknown>;
  const ids = new Set(chapters.flatMap((c) => c.notions.map((n) => n.id)));
  const lecture = typeof r.lecture === "string" && LECTURE.test(r.lecture) ? r.lecture : undefined;
  const date = typeof r.date === "string" && !Number.isNaN(Date.parse(r.date)) ? r.date : now.toISOString();
  return {
    id,
    title: (text(r.titre, MAX_TITLE) || "Mon cours"),
    ...(lecture ? { lecture } : {}),
    chapters,
    mock: { state: stateOf(mock.etat), session: typeof mock.session === "string" && SESSION.test(mock.session) ? mock.session : "" },
    next: typeof r.suivante === "string" && ids.has(r.suivante) ? r.suivante : null,
    exercise: typeof r.exercice === "string" && ids.has(r.exercice) ? r.exercice : null,
    date,
    synced: true,
  };
}

/** E1: kept name: a new page, from the answer of POST /examen. */
export const newExam = readSpace;

/** The query kept in the board (`examen=1&…`), shortened to MAX_QUERY: the lessons first,
 * then the notions' names. */
export function examQuery(page: ExamPage): string {
  const all = notionsOf(page).slice(0, MAX_NOTIONS);
  const states = [...all.map((n) => n.state), page.mock.state].join("");
  const build = (names: string[], sessions: boolean): string => {
    const q = new URLSearchParams(EXAM_QUERY);
    if (page.lecture) q.set("lecture", page.lecture);
    q.set("t", page.title);
    for (const n of names) q.append("n", n);
    q.set("e", states);
    if (sessions) q.set("s", [...all.map((n) => n.session), page.mock.session].join("."));
    return q.toString();
  };
  const names = all.map((n) => n.title);
  let out = build(names, true);
  if (out.length <= MAX_QUERY) return out;
  out = build(names, false);
  for (let cut = 60; out.length > MAX_QUERY && cut >= 10; cut -= 10) {
    out = build(names.map((n) => n.slice(0, cut)), false);
  }
  return out;
}

export function isExamQuery(query: string): boolean {
  return query === EXAM_QUERY || query.startsWith(`${EXAM_QUERY}&`);
}

/** The page kept in a board (one chapter, the notions known by their place), or null when the
 * board is not a page « Mon examen ». */
export function examOf(board: Pick<SavedBoard, "id" | "query" | "date" | "title">): ExamPage | null {
  if (!isExamQuery(board.query)) return null;
  const q = new URLSearchParams(board.query);
  const names = q.getAll("n").filter((n) => n.trim()).slice(0, MAX_NOTIONS);
  if (!names.length) return null;
  const states = [...(q.get("e") ?? "")].map(stateOf);
  const sessions = (q.get("s") ?? "").split(".").map((s) => (SESSION.test(s) ? s : ""));
  const lecture = q.get("lecture") ?? "";
  const title = (q.get("t") ?? "").trim() || board.title;
  const notions = names.map((n, i) => ({ id: String(i), title: n, state: states[i] ?? "-", session: sessions[i] ?? "" }));
  return {
    id: board.id,
    title,
    ...(LECTURE.test(lecture) ? { lecture } : {}),
    chapters: [{ id: "c0", title, notions }],
    mock: { state: states[names.length] ?? "-", session: sessions[names.length] ?? "" },
    next: nextOf(notions),
    exercise: null,
    date: board.date,
    synced: false,
  };
}

function nextOf(notions: readonly Notion[]): string | null {
  const going = notions.find((n) => n.state === "e");
  if (going) return going.id;
  const last = notions.map((n) => n.state).lastIndexOf("v");
  const after = [...notions.slice(last + 1), ...notions.slice(0, last + 1)];
  return after.find((n) => n.state === "-")?.id ?? null;
}

/** The board of « Mes tableaux » for this page: done once every notion and the mock exam
 * are seen. */
export function examBoard(page: ExamPage): SavedBoard {
  const all = notionsOf(page);
  const done = all.every((n) => n.state === "v") && page.mock.state === "v";
  return {
    id: page.id,
    title: `Mon cours : ${page.title}`.slice(0, MAX_TITLE),
    mode: "exam",
    subject: guessSubject({ title: `${page.title} ${all.map((n) => n.title).join(" ")}` }),
    date: page.date,
    state: done ? "terminee" : "en_cours",
    query: examQuery(page),
  };
}

/** The notion (or the mock exam, `MOCK`) a rank names in this page: its id, or (a lesson begun
 * before B3) its place. */
export function rankKey(page: ExamPage, rank: Rank): string | null {
  if (rank === MOCK) return MOCK;
  const all = notionsOf(page);
  if (all.some((n) => n.id === rank)) return rank;
  if (/^\d{1,2}$/.test(rank)) return all[Number(rank)]?.id ?? null;
  return null;
}

/** The page with the state (and the lesson) of a notion changed, here only (a page not kept on
 * the API); a notion seen stays seen when it is opened again. */
export function withNotion(page: ExamPage, rank: Rank, state: NotionState, session = ""): ExamPage {
  const key = rankKey(page, rank);
  if (!key) return page;
  const change = <T extends { state: NotionState; session: string }>(n: T): T => ({
    ...n,
    state: n.state === "v" && state === "e" ? "v" : state,
    session: session && SESSION.test(session) ? session : n.session,
  });
  if (key === MOCK) return { ...page, mock: change(page.mock) };
  const chapters = page.chapters.map((c) => ({ ...c, notions: c.notions.map((n) => (n.id === key ? change(n) : n)) }));
  return { ...page, chapters, next: nextOf(chapters.flatMap((c) => c.notions)) };
}

export function examHref(id: string): string {
  return `/examen?id=${encodeURIComponent(id)}`;
}

export const MOCK_TITLE = "Examen blanc";

/** The notions sent with a lesson (MAX_NOTIONS at most): those of its chapter first. */
function sentNotions(page: ExamPage, key: string): string[] {
  const chapter = page.chapters.find((c) => c.notions.some((n) => n.id === key));
  const first = chapter ? chapter.notions : [];
  const rest = notionsOf(page).filter((n) => !first.includes(n));
  return [...first, ...rest].slice(0, MAX_NOTIONS).map((n) => n.title);
}

/** The address of a notion's board (or of the mock exam). `gone`: the course is no longer on
 * the API: the board follows the curriculum, without it. A lesson already written is taken up
 * (`session`), never written again. */
export function boardUrl(page: ExamPage, rank: Rank, gone = false): string {
  const key = rankKey(page, rank) ?? MOCK;
  const notion = notionsOf(page).find((n) => n.id === key);
  const name = key === MOCK ? MOCK_TITLE : notion?.title ?? "";
  const q = new URLSearchParams();
  if (page.lecture && !gone) {
    q.set("lecture", page.lecture);
    q.set("demande", name);
  } else {
    q.set("enonce", name);
  }
  q.set("mode", "notion");
  q.set("examen", page.id);
  q.set("rang", key);
  q.set("sujet", page.title);
  // R10 (feedback 68): a notion's board knows the page's notions too (another one asked
  // during its lesson opens its own board of the page)
  for (const n of sentNotions(page, key)) q.append("n", n);
  const item = key === MOCK ? page.mock : notion;
  if (item?.session && item.state !== "-") q.set("session", item.session);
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
  const rank = params.get("rang") ?? "";
  if (!ID.test(id)) return null;
  if (rank !== MOCK && !/^n\d{1,4}$/.test(rank) && !/^\d$/.test(rank)) return null;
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

export const CREATE_FAILED = "Je n'ai pas pu préparer ton cours. Réessaie.";

function detail(body: { detail?: { message?: unknown } | string }): string {
  const d = body.detail;
  if (d && typeof d === "object" && typeof d.message === "string") return d.message;
  return typeof d === "string" ? d : "";
}

/** POST /examen: the page, at once (0 or 1 short call on the API). */
export async function createExam(lecture: string, demande: string, fetcher: typeof fetch = fetch): Promise<CreateResult> {
  try {
    const res = await withTerms(() => fetcher(apiPath("examen"), writeInit("POST", { lecture: lecture || undefined, demande: demande.slice(0, 2000) }))); // D3
    const body = (await res.json().catch(() => ({}))) as { detail?: { message?: unknown } | string };
    if (!res.ok) return { error: detail(body) || (res.status === 404 ? "Ton cours n'est plus disponible : dépose-le à nouveau." : CREATE_FAILED) };
    const page = readSpace(body);
    return page ? { page } : { error: CREATE_FAILED };
  } catch {
    return { error: CREATE_FAILED };
  }
}

/** GET /examen/{id}: the course kept with the account; null when it is not (404) or the API
 * cannot say. */
export async function fetchSpace(id: string, fetcher: typeof fetch = fetch): Promise<ExamPage | null> {
  try {
    const res = await fetcher(apiPath(`examen/${encodeURIComponent(id)}`), { credentials: "same-origin", cache: "no-store" });
    return res.ok ? readSpace(await res.json()) : null;
  } catch {
    return null;
  }
}

/** POST /examen/importer: a page made before B3 (read from « Mes tableaux ») kept on the API. */
export async function importSpace(page: ExamPage, fetcher: typeof fetch = fetch): Promise<ExamPage | null> {
  const all = notionsOf(page);
  try {
    const res = await withTerms(() => fetcher(apiPath("examen/importer"), writeInit("POST", {
      id: page.id,
      titre: page.title,
      lecture: page.lecture,
      notions: all.map((n) => n.title),
      etats: [...all.map((n) => n.state), page.mock.state].join(""),
      sessions: [...all.map((n) => n.session), page.mock.session],
    })));
    return res.ok ? readSpace(await res.json()) : null;
  } catch {
    return null;
  }
}

/** One change of the plan (POST /examen/{id}/plan), made on the API, no model. */
export type PlanChange =
  | { op: "renommer"; cible: string; titre: string }
  | { op: "deplacer"; cible: string; chapitre?: string; position: number }
  | { op: "retirer"; cible: string }
  | { op: "ajouter"; phrase: string; chapitre?: string }
  | { op: "chapitre"; titre: string };

export type ChangeResult = { page: ExamPage } | { error: string };
export const CHANGE_FAILED = "Je n'ai pas pu changer ton plan. Réessaie.";

export async function changePlan(id: string, change: PlanChange, fetcher: typeof fetch = fetch): Promise<ChangeResult> {
  try {
    const res = await withTerms(() => fetcher(apiPath(`examen/${encodeURIComponent(id)}/plan`), writeInit("POST", change)));
    const body = (await res.json().catch(() => ({}))) as Record<string, unknown>;
    if (!res.ok) return { error: detail(body as { detail?: string }) || CHANGE_FAILED };
    const page = readSpace(body);
    return page ? { page } : { error: CHANGE_FAILED };
  } catch {
    return { error: CHANGE_FAILED };
  }
}

/** POST /examen/{id}/etat: a notion's board opened (« En cours ») or finished (« Vue »). */
export async function sendState(id: string, notion: string, state: "e" | "v", session: string, fetcher: typeof fetch = fetch): Promise<ExamPage | null> {
  try {
    const res = await fetcher(apiPath(`examen/${encodeURIComponent(id)}/etat`), writeInit("POST", { notion, etat: state, session: SESSION.test(session) ? session : "" }));
    return res.ok ? readSpace(await res.json()) : null;
  } catch {
    return null;
  }
}

/** POST /examen/{id}/exercice: the small exercise after a notion answered or skipped. */
export async function exerciseDone(id: string, notion: string, fetcher: typeof fetch = fetch): Promise<ExamPage | null> {
  try {
    const res = await fetcher(apiPath(`examen/${encodeURIComponent(id)}/exercice`), writeInit("POST", { notion }));
    return res.ok ? readSpace(await res.json()) : null;
  } catch {
    return null;
  }
}

/** GET /examen/cours: the courses of the account, the most recently used first. */
export async function myCourses(fetcher: typeof fetch = fetch): Promise<ExamPage[]> {
  try {
    const res = await fetcher(apiPath("examen/cours"), { credentials: "same-origin", cache: "no-store" });
    if (!res.ok) return [];
    const body = (await res.json()) as { cours?: unknown };
    return (Array.isArray(body.cours) ? body.cours : []).map((c) => readSpace(c)).filter((p): p is ExamPage => !!p);
  } catch {
    return [];
  }
}

export type PrepareResult = "ok" | "gone" | "error";

/** E2 (feedback 63): the page opened: the text of each notion's pages is prepared on the API
 * (no model, nothing billed), so that a board opened starts at once. `gone`: the course is no
 * longer on the API (the boards follow the curriculum). */
export async function prepareExam(page: { lecture?: string; notions: string[] }, fetcher: typeof fetch = fetch): Promise<PrepareResult> {
  if (!page.lecture) return "error";
  try {
    const res = await withTerms(() => fetcher(apiPath("examen/preparer"), writeInit("POST", { lecture: page.lecture, notions: page.notions.slice(0, PLAN_NOTIONS) }))); // D3
    if (res.status === 404) return "gone";
    return res.ok ? "ok" : "error";
  } catch {
    return "error";
  }
}
