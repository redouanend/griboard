// E1: the state of a notion of a page « Mon examen », written in its board (the server once
// signed in, the browser otherwise). Never throws: a lesson is never stopped by it.
import { boardStore } from "@/lib/compte/boards";
import type { BoardStore } from "@/lib/tableaux/store";

import { examBoard, examOf, withNotion, type ExamPage, type NotionState, type Rank } from "./exam";

export async function loadExam(id: string, store?: BoardStore): Promise<ExamPage | null> {
  try {
    const boards = await (store ?? (await boardStore())).list();
    const board = boards.find((b) => b.id === id);
    return board ? examOf(board) : null;
  } catch {
    return null;
  }
}

export async function saveExam(page: ExamPage, store?: BoardStore): Promise<void> {
  try {
    await (store ?? (await boardStore())).save(examBoard(page));
  } catch {
    // storage refused: the page forgets this state
  }
}

/** The notion `rank` of the page `id` marked `state` (with its lesson); the page after it. */
export async function markNotion(id: string, rank: Rank, state: NotionState, session = "", store?: BoardStore): Promise<ExamPage | null> {
  const s = store ?? (await boardStore().catch(() => undefined));
  if (!s) return null;
  const page = await loadExam(id, s);
  if (!page) return null;
  const next = withNotion(page, rank, state, session);
  await saveExam(next, s);
  return next;
}
