// M1: the lessons of the content bench (`cli contenu`, docs/recette/contenu/<dossier>/), listed
// by the API (read only, closed in production) and replayed on /dev/banc by the normal player.

export type Visual = {
  figures?: number;
  animated_figures?: string[];
  linked_curves?: string[];
  gestures?: number;
  animated_vars?: string[];
  refusals_about?: number;
  refusal_kinds?: Record<string, number>;
  dropped_animated?: string[];
};
export type BenchLesson = { id: string; statut: string; modele: string; visuel: Visual };
export type BenchFolder = { nom: string; lecons: BenchLesson[] };

// the same names as the API accepts (`banc_contenu.folder`, `_ID`)
const FOLDER = /^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$/;
const LESSON = /^[a-z][a-z0-9]*(?:-[a-z0-9]+)+$/;

/** The address of a lesson's whole scenario, or null for a name the API would refuse. */
export function benchSource(folder: string, lesson: string): string | null {
  if (!FOLDER.test(folder) || folder.includes("..") || !LESSON.test(lesson)) return null;
  return `/api/scenario/banc/${encodeURIComponent(folder)}/${encodeURIComponent(lesson)}`;
}

/** The key of the player (its resume storage): one per lesson of a folder. */
export function benchName(folder: string, lesson: string): string {
  return `banc-${folder}-${lesson}`;
}

/** One line of measures: « 2 figures, 1 animée, 1 courbe liée, 6 gestes, 0 refus ». */
export function visualLine(v: Visual): string {
  const n = (k: number, one: string, many: string) => `${k} ${k > 1 ? many : one}`;
  const kinds = Object.entries(v.refusal_kinds ?? {})
    .map(([k, c]) => `${k} ${c}`)
    .join(", ");
  const refusals = v.refusals_about ?? 0;
  return [
    n(v.figures ?? 0, "figure", "figures"),
    n((v.animated_figures ?? []).length, "animée", "animées"),
    n((v.linked_curves ?? []).length, "courbe liée", "courbes liées"),
    n(v.gestures ?? 0, "geste", "gestes"),
    `${n(refusals, "refus", "refus")} sur figure animée${kinds ? ` (${kinds})` : ""}`,
    n((v.dropped_animated ?? []).length, "animé retiré", "animés retirés"),
  ].join(" · ");
}
