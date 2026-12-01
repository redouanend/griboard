// The example lessons played on /lecon/[exemple] until the model writes lessons (S07–S08).
export const EXAMPLES = [
  "cone",
  "pont",
  "gradient",
  "probas",
  "histoire",
  "cone-cahier",
  "reservoir",
  "probas-cahier",
];

// Acceptance scenarios of the prompt (S07): /lecon/recette-NN plays docs/recette/scenarios/NN-*.json.
export const RECETTE = /^recette-(\d{2})$/;

/** Where the loader fetches a lesson: an example, or an acceptance scenario. */
export function lessonSource(name: string): string | null {
  const m = RECETTE.exec(name);
  if (m) return `/api/scenario/recette/${m[1]}`;
  return EXAMPLES.includes(name) ? `/api/scenario/exemples/${name}` : null;
}
