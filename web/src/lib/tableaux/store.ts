// S14e: « Mes tableaux »: the lessons of the student. Without an account the list is kept in
// the browser; B0a: signed in, the server keeps it (`serverBoards`), the browser's copy stays as
// a backup when offline and is sent once at sign-in (`sendLocalOnce`). One entry per lesson « au fil »: what the shelf shows and what opens the lesson again
// (S11g: `?session=`). No answer of the student and no content of the lesson is kept here.
import { apiPath } from "@/lib/api";
import { writeInit } from "@/lib/compte/account";
import { plain, type Mode } from "@/lib/home/mode";

import { guessSubject, SUBJECT_IDS, type Subject, type SubjectSource } from "./subject";

// SN4: `a_relire`: the API no longer has the lesson, its copy in this browser can be read again
export type BoardState = "en_cours" | "terminee" | "expiree" | "a_relire";

export interface SavedBoard {
  /** The session of the lesson (API). */
  id: string;
  title: string;
  mode: Mode;
  subject: Subject;
  /** When the lesson was first written (ISO). */
  date: string;
  state: BoardState;
  /** The request of `/lecon/nouvelle` (without the session), to open the lesson again. */
  query: string;
}

/** The storage of the boards. Asynchronous: the browser today, the server with the accounts. */
export interface BoardStore {
  list(): Promise<SavedBoard[]>;
  /** Adds a lesson, or updates it (its first date is kept, a finished lesson stays finished). */
  save(board: SavedBoard): Promise<void>;
  setState(id: string, state: BoardState): Promise<void>;
}

export const BOARDS_KEY = "griboard.tableaux";
export const SHELF_KEY = "griboard.etagere";
/** The oldest lessons leave the list beyond this. */
export const MAX_BOARDS = 60;
export const MAX_TITLE = 120;
/** The statement typed is only kept shortened (the lesson is on the API, not here). */
export const MAX_STATEMENT = 300;
export const MAX_QUERY = 1200;
/** E1: the query of a page « Mon examen » starts with this (lib/examen/exam.ts). */
export const EXAM_QUERY = "examen=1";

const ID = /^[A-Za-z0-9_-]{1,40}$/;
const MODES: readonly Mode[] = ["exercise", "notion", "exam"];
const STATES: readonly BoardState[] = ["en_cours", "terminee", "expiree", "a_relire"];

function valid(raw: unknown): SavedBoard | null {
  const b = (raw ?? {}) as Record<string, unknown>;
  if (typeof b.id !== "string" || !ID.test(b.id)) return null;
  if (typeof b.title !== "string" || !b.title.trim()) return null;
  if (typeof b.date !== "string" || Number.isNaN(Date.parse(b.date))) return null;
  if (typeof b.query !== "string" || b.query.length > MAX_QUERY) return null;
  return {
    id: b.id,
    title: b.title.trim().slice(0, MAX_TITLE),
    mode: MODES.includes(b.mode as Mode) ? (b.mode as Mode) : "notion",
    subject: SUBJECT_IDS.includes(b.subject as Subject) ? (b.subject as Subject) : "autre",
    date: b.date,
    state: STATES.includes(b.state as BoardState) ? (b.state as BoardState) : "en_cours",
    query: b.query,
  };
}

/** Most recent first (the same date: the order given). */
export function byDate(boards: readonly SavedBoard[]): SavedBoard[] {
  return [...boards].sort((a, b) => Date.parse(b.date) - Date.parse(a.date));
}

export function parseBoards(text: string | null): SavedBoard[] {
  try {
    const raw = JSON.parse(text ?? "null") as { boards?: unknown } | null;
    if (!Array.isArray(raw?.boards)) return [];
    const seen = new Set<string>();
    const out: SavedBoard[] = [];
    for (const one of raw.boards) {
      const b = valid(one);
      if (!b || seen.has(b.id)) continue;
      seen.add(b.id);
      out.push(b);
    }
    return byDate(out).slice(0, MAX_BOARDS);
  } catch {
    return [];
  }
}

/** `boards` with `board` added or updated. */
export function withBoard(boards: readonly SavedBoard[], board: SavedBoard): SavedBoard[] {
  const clean = valid(board);
  if (!clean) return [...boards];
  const old = boards.find((b) => b.id === clean.id);
  const next: SavedBoard = old ? { ...clean, date: old.date, state: old.state === "terminee" && clean.state === "en_cours" ? "terminee" : clean.state } : clean;
  return byDate([next, ...boards.filter((b) => b.id !== clean.id)]).slice(0, MAX_BOARDS);
}

export function withState(boards: readonly SavedBoard[], id: string, state: BoardState): SavedBoard[] {
  return boards.map((b) => (b.id === id ? { ...b, state } : b));
}

/** The boards kept in the browser (`localStorage`). A storage refused: an empty list, nothing kept. */
export function localBoards(storage: Pick<Storage, "getItem" | "setItem">): BoardStore {
  const read = (): SavedBoard[] => {
    try {
      return parseBoards(storage.getItem(BOARDS_KEY));
    } catch {
      return [];
    }
  };
  const write = (boards: SavedBoard[]): void => {
    try {
      storage.setItem(BOARDS_KEY, JSON.stringify({ v: 1, boards }));
    } catch {
      // storage full or refused: the list is not kept
    }
  };
  return {
    list: async () => read(),
    save: async (board) => write(withBoard(read(), board)),
    setState: async (id, state) => {
      const boards = read();
      if (boards.some((b) => b.id === id && b.state !== state)) write(withState(boards, id, state));
    },
  };
}

/** B0a: the boards of the signed-in student, on the server (`/api/tableaux`). Throws when the
 * server cannot be reached or refuses (the caller falls back on the browser's copy). */
export function serverBoards(fetcher: typeof fetch = fetch): BoardStore {
  const ok = (res: Response): Response => {
    if (!res.ok) throw new Error(`tableaux: ${res.status}`);
    return res;
  };
  return {
    list: async () => {
      const res = ok(await fetcher(apiPath("tableaux"), { credentials: "same-origin", cache: "no-store" }));
      return parseBoards(await res.text());
    },
    save: async (board) => {
      const clean = valid(board);
      if (!clean) return;
      ok(await fetcher(apiPath(`tableaux/${encodeURIComponent(clean.id)}`), writeInit("PUT", clean)));
    },
    setState: async (id, state) => {
      ok(await fetcher(apiPath(`tableaux/${encodeURIComponent(id)}/etat`), writeInit("POST", { state })));
    },
  };
}

/** B0a: the server first, the browser's copy always written too, and read when the server
 * cannot answer (offline). Never throws. */
export function withBackup(server: BoardStore, local: BoardStore): BoardStore {
  return {
    list: async () => {
      try {
        return await server.list();
      } catch {
        return local.list();
      }
    },
    save: async (board) => {
      await local.save(board);
      await server.save(board).catch(() => undefined);
    },
    setState: async (id, state) => {
      await local.setState(id, state);
      await server.setState(id, state).catch(() => undefined);
    },
  };
}

export const SENT_KEY = "griboard.tableaux-envoyes";

/** B0a: the boards of this browser (made without an account) sent once to the account of
 * `studentId`. True when sent now. */
export async function sendLocalOnce(studentId: string, storage: Pick<Storage, "getItem" | "setItem">, fetcher: typeof fetch = fetch): Promise<boolean> {
  try {
    if (storage.getItem(SENT_KEY) === studentId) return false;
    const boards = parseBoards(storage.getItem(BOARDS_KEY));
    if (boards.length) {
      const res = await fetcher(apiPath("tableaux/import"), writeInit("POST", { boards }));
      if (!res.ok) return false;
    }
    storage.setItem(SENT_KEY, studentId);
    return boards.length > 0;
  } catch {
    return false; // offline: sent at the next visit
  }
}

/** B0a: signed out or account erased: the copy of this browser leaves with the account. */
export function forgetLocal(storage: Pick<Storage, "removeItem">): void {
  try {
    storage.removeItem(BOARDS_KEY);
    storage.removeItem(SENT_KEY);
  } catch {
    // storage refused
  }
}

// what the loader adds to the address by itself, or only for one visit (B0a: `compte`, the
// return of a sign-in)
const NOT_KEPT = ["session", "carte", "vitesse", "dev", "compte"];

/** The request to keep, from the address of the lesson: the statement shortened, no session. */
export function boardQuery(params: URLSearchParams): string {
  const q = new URLSearchParams(params);
  for (const name of NOT_KEPT) q.delete(name);
  const statement = q.get("enonce");
  q.sort();
  if (statement === null) return q.toString();
  // accents and other alphabets take up to 9 characters each once in an address: cut further
  let cut = statement.trim().slice(0, MAX_STATEMENT);
  for (;;) {
    q.set("enonce", cut);
    if (q.toString().length <= MAX_QUERY || cut.length <= 1) return q.toString();
    cut = cut.slice(0, Math.ceil(cut.length / 2));
  }
}

/** The entry of a lesson whose plan just arrived (or of a lesson taken up again). */
export function boardOf(id: string, header: (SubjectSource & { mode?: unknown }) | null | undefined, params: URLSearchParams, now: Date = new Date()): SavedBoard | null {
  const title = typeof header?.title === "string" ? header.title.trim().slice(0, MAX_TITLE) : "";
  const query = boardQuery(params);
  if (!ID.test(id) || !title || query.length > MAX_QUERY) return null;
  const asked = params.get("mode");
  const mode = MODES.includes(header?.mode as Mode) ? (header?.mode as Mode) : MODES.includes(asked as Mode) ? (asked as Mode) : "notion";
  return { id, title, mode, subject: guessSubject(header), date: now.toISOString(), state: "en_cours", query };
}

/** The address that opens the lesson again (S11g: the session in the address). */
export function boardHref(board: SavedBoard): string {
  // E1: a page « Mon examen » opens the page, never a lesson
  if (board.query === EXAM_QUERY || board.query.startsWith(`${EXAM_QUERY}&`)) return `/examen?id=${encodeURIComponent(board.id)}`;
  return `/lecon/nouvelle?${board.query}${board.query ? "&" : ""}session=${encodeURIComponent(board.id)}`;
}

export interface BoardFilter {
  subject?: Subject | "";
  mode?: Mode | "";
  search?: string;
}

/** The boards of the big page: most recent first, by subject, by mode, by words of the title. */
export function filterBoards(boards: readonly SavedBoard[], filter: BoardFilter): SavedBoard[] {
  const words = plain(filter.search ?? "").split(" ").filter(Boolean);
  return byDate(boards).filter((b) => {
    if (filter.subject && b.subject !== filter.subject) return false;
    if (filter.mode && b.mode !== filter.mode) return false;
    const title = plain(b.title);
    return words.every((w) => title.includes(w));
  });
}

const MONTHS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];

/** « Aujourd'hui », « Hier », « 6 déc. » (the year when it is not this one), in local time. */
export function dateLabel(iso: string, now: Date = new Date()): string {
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "";
  const day = (x: Date) => Math.round(new Date(x.getFullYear(), x.getMonth(), x.getDate()).getTime() / 86_400_000);
  const ago = day(now) - day(d);
  if (ago === 0) return "Aujourd'hui";
  if (ago === 1) return "Hier";
  const short = `${d.getDate()} ${MONTHS[d.getMonth()]}`;
  return d.getFullYear() === now.getFullYear() ? short : `${short} ${d.getFullYear()}`;
}

/** S11g: what the lesson page says of a lesson the API no longer has (the same words here). */
export const BOARD_GONE = "Cette leçon n'est plus disponible : elle a expiré. Tu peux en lancer une nouvelle.";

export const STATE_LABELS: Record<BoardState, string> = {
  en_cours: "En cours",
  terminee: "Terminée",
  expiree: "Plus disponible",
  a_relire: "À relire (sans voix)",
};

/** B3: the courses (pages « Mon cours ») before the boards, each in its order. */
export function coursesFirst<T extends { mode: Mode }>(boards: readonly T[]): T[] {
  return [...boards.filter((b) => b.mode === "exam"), ...boards.filter((b) => b.mode !== "exam")];
}
