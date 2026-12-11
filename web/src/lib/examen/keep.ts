// E1: the state of a notion of a page « Mon examen », B3: of a course. Kept on the API with the
// account (its plan and progress), and in its board of « Mes tableaux » (listed there, and a
// page made before B3 is read from it, then kept on the API). Never throws: a lesson is never
// stopped by it.
import { boardStore } from "@/lib/compte/boards";
import type { BoardStore } from "@/lib/tableaux/store";

import { examBoard, examOf, fetchSpace, importSpace, rankKey, sendState, withNotion, type ExamPage, type NotionState, type Rank } from "./exam";

export async function loadBoardExam(id: string, store?: BoardStore): Promise<ExamPage | null> {
  try {
    const boards = await (store ?? (await boardStore())).list();
    const board = boards.find((b) => b.id === id);
    return board ? examOf(board) : null;
  } catch {
    return null;
  }
}

/** The course `id`: from the API; else its board (a page made before B3), then kept on the API
 * (`importSpace`), else as the board has it (`synced` false). */
export async function loadExam(id: string, store?: BoardStore, fetcher: typeof fetch = fetch): Promise<ExamPage | null> {
  const kept = await fetchSpace(id, fetcher);
  if (kept) return kept;
  const local = await loadBoardExam(id, store);
  if (!local) return null;
  return (await importSpace(local, fetcher)) ?? local;
}

export async function saveExam(page: ExamPage, store?: BoardStore): Promise<void> {
  try {
    await (store ?? (await boardStore())).save(examBoard(page));
  } catch {
    // storage refused: « Mes tableaux » forgets this state
  }
}

/** The notion `rank` of the course `id` marked `state` (with its lesson); the page after it. */
export async function markNotion(id: string, rank: Rank, state: NotionState, session = "", store?: BoardStore, fetcher: typeof fetch = fetch): Promise<ExamPage | null> {
  const s = store ?? (await boardStore().catch(() => undefined));
  const page = await loadExam(id, s, fetcher);
  if (!page) return null;
  const key = rankKey(page, rank);
  if (!key || state === "-") return page;
  const next = (page.synced ? await sendState(id, key, state, session, fetcher) : null) ?? withNotion(page, key, state, session);
  if (s) await saveExam(next, s);
  return next;
}
