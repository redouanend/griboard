// SN4: the next visit. A board opened again from « Mes tableaux » shows its last state, a
// one-sentence recall and the next objective (no welcome again). The lessons live ≈ 1 h on the
// API: a copy of the last ones (header and steps, never the voice) is kept in the browser, so
// a lesson the API no longer has can still be read again (nothing is generated again).
import type { Scenario } from "@/lib/scenario/types";

export interface RevisitNote {
  recall: string; // what was seen, one sentence
  next: string; // the next objective ("" : none)
}

const quoted = (titles: string[]) => {
  const t = titles.map((x) => `« ${x} »`);
  return t.length > 1 ? `${t.slice(0, -1).join(", ")} et ${t[t.length - 1]}` : t[0];
};

/** The recall and the next objective of a lesson left at the step `stepId` (not finished: it
 * is the next objective). Titles come from the plan (the opening steps of the player have none). */
export function revisitNote(scenario: Pick<Scenario, "header" | "steps">, stepId: string | undefined): RevisitNote {
  const plan = scenario.header.plan ?? [];
  const at = plan.findIndex((p) => p.id === stepId);
  const seen = (at < 0 ? [] : plan.slice(0, at)).map((p) => p.title.trim()).filter(Boolean);
  const recall = !seen.length
    ? "La dernière fois, on venait de commencer."
    : `La dernière fois, on a vu ${seen.length > 3 ? "notamment " : ""}${quoted(seen.slice(-3))}.`;
  const title = at < 0 ? "" : plan[at].title.trim();
  return { recall, next: title ? `Prochain objectif : « ${title} ».` : "" };
}

// --- the copy kept in the browser ---------------------------------------------------------------

export const LESSON_KEPT_PREFIX = "griboard.lecon.";
export const LESSONS_INDEX_KEY = "griboard.lecons";
/** The copies kept (the most recent lessons): a lesson is 20 to 80 kB, the storage ≈ 5 MB. */
export const MAX_KEPT_LESSONS = 8;
export const REREAD_NOTE = "Relecture : cette leçon n'est plus chez le tuteur. Tu peux la relire (sans voix ni questions au tuteur) ; pour aller plus loin, lance une nouvelle leçon.";

type Store = Pick<Storage, "getItem" | "setItem" | "removeItem">;
export interface KeptLesson {
  header: Scenario["header"];
  steps: Scenario["steps"][number][];
  // B2: where the answer zones are written (A2 `ancres`, R18 `pages`), for a replay laid out as played
  fil?: { ancres?: Record<string, string>; pages?: Record<string, string> };
}

function index(storage: Pick<Storage, "getItem">): string[] {
  try {
    const raw = JSON.parse(storage.getItem(LESSONS_INDEX_KEY) ?? "[]");
    return Array.isArray(raw) ? raw.filter((x): x is string => typeof x === "string") : [];
  } catch {
    return [];
  }
}

/** Keeps the lesson written so far under its session id (most recent last in the index); the
 * oldest copies leave beyond MAX_KEPT_LESSONS, and one more when the storage is full. Never
 * throws: without a copy the lesson simply cannot be read again once expired. */
export function keepLesson(storage: Store, id: string, lesson: KeptLesson | null): void {
  if (!id || !lesson?.header || !lesson.steps?.length) return;
  try {
    let ids = [...index(storage).filter((x) => x !== id), id];
    const drop = (n: number) => {
      for (const old of ids.slice(0, n)) storage.removeItem(LESSON_KEPT_PREFIX + old);
      ids = ids.slice(n);
    };
    if (ids.length > MAX_KEPT_LESSONS) drop(ids.length - MAX_KEPT_LESSONS);
    const fil = lesson.fil && (lesson.fil.ancres || lesson.fil.pages) ? { fil: lesson.fil } : {};
    const text = JSON.stringify({ v: 1, header: lesson.header, steps: lesson.steps, ...fil });
    try {
      storage.setItem(LESSON_KEPT_PREFIX + id, text);
    } catch {
      if (ids.length > 1) drop(Math.min(ids.length - 1, 2)); // full: the oldest leave, one more try
      storage.setItem(LESSON_KEPT_PREFIX + id, text);
    }
    storage.setItem(LESSONS_INDEX_KEY, JSON.stringify(ids));
  } catch {
    // storage refused or still full: no copy
  }
}

/** The copy of a lesson, null when there is none (or it cannot be read). */
export function loadLesson(storage: Pick<Storage, "getItem">, id: string): KeptLesson | null {
  try {
    const raw = JSON.parse(storage.getItem(LESSON_KEPT_PREFIX + id) ?? "null") as Partial<KeptLesson> | null;
    if (!raw?.header || typeof raw.header !== "object" || !Array.isArray(raw.steps) || !raw.steps.length) return null;
    if (!Array.isArray((raw.header as { plan?: unknown }).plan)) return null;
    const fil = raw.fil && typeof raw.fil === "object" ? { fil: raw.fil } : {};
    return { header: raw.header as Scenario["header"], steps: raw.steps, ...fil };
  } catch {
    return null;
  }
}
