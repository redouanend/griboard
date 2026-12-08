// S14: the mode of a lesson guessed on the home page, from what the student types or drops.
// Simple rules, no model: the bubble of the guessed mode lights up, a click changes it (and a
// mode chosen by hand is kept until the field is emptied).
import type { LiveRequest } from "@/lib/lesson/live";

export type Mode = LiveRequest["mode"];

export const MODES: readonly { value: Mode; label: string }[] = [
  { value: "notion", label: "Une notion" },
  { value: "exercise", label: "Un exercice" },
  { value: "exam", label: "Un examen" },
];

export const DEFAULT_MODE: Mode = "notion";
/** A text this long is a statement pasted, not the name of a notion. */
export const LONG_TEXT = 140;

/** Lower case, no accents, plain apostrophes and single spaces. */
export function plain(text: string): string {
  return text.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[’`]/g, "'").replace(/\s+/g, " ").trim();
}

const STARTS_AS_EXERCISE = /^(exercice|exo|probleme|enonce)\b/;
const EXAM = /\b(examen|examens|exam|partiel|partiels|controle|ds|devoir surveille|interro|interrogation|evaluation|bac|brevet|concours|annale|annales|rattrapage|rattrapages|revise|reviser|revision|revisions)\b/;
const EXERCISE_WORDS = /\b(exercice|exo|calcule|calculer|calculez|determine|determiner|determinez|demontre|demontrer|demontrez|montrer que|montre que|montrez que|resous|resoudre|resolvez|soit|soient|on considere|on donne|on note|en deduire|deduis|justifie|justifier)\b/;
// a number with a unit, an equation with a number, a numbered question
const QUANTITY = /\d\s?(m\/s|km\/h|km|cm|mm|m|kg|mg|hz|mol|ml|min|°c|°|%|€)(?![a-z])/;
const EQUATION = /(\d\s*=|=\s*[-+]?\d|[a-z]\s*\(\s*[a-z]\s*\)\s*=)/;
const NUMBERED = /(^|\s)(\d[).]|[a-d]\))\s/;

/** The mode guessed from a typed (or pasted) text. */
export function guessMode(text: string): Mode {
  const t = plain(text);
  if (!t) return DEFAULT_MODE;
  if (STARTS_AS_EXERCISE.test(t)) return "exercise";
  if (EXAM.test(t)) return "exam";
  if (EXERCISE_WORDS.test(t) || QUANTITY.test(t) || EQUATION.test(t) || NUMBERED.test(t) || t.length >= LONG_TEXT) return "exercise";
  return "notion";
}

const EXAM_FILE = /(^|[^a-z])(examen|exam|partiel|partiels|annale|annales|sujet|ds|controle|interro|bac|brevet|concours|rattrapage)([^a-z]|$)/;
const COURSE_FILE = /(^|[^a-z])(cours|chapitre|lecon|poly|polycopie|slides|diapo|diapos|diaporama|resume|fiche|cm)([^a-z]|$)/;
const SLIDES = /\.(pptx?|key|odp)$/;

/** The mode guessed from the name of a file dropped or picked: a subject of exam, a course
 * (slides, chapter), otherwise an exercise (the photo of a statement is the usual case). */
export function guessFileMode(name: string): Mode {
  const n = plain(name);
  if (EXAM_FILE.test(n)) return "exam";
  if (COURSE_FILE.test(n) || SLIDES.test(n)) return "notion";
  return "exercise";
}

/** What the field holds when the mode is guessed. */
export interface Entry {
  text: string;
  fileName?: string; // a file dropped or picked
  link?: boolean; // a link given instead of a text
}

/** The mode shown: the one chosen by hand, else guessed (the file first, then the text; a
 * link alone is a course to explain). */
export function modeOf(entry: Entry, chosen: Mode | null): Mode {
  if (chosen) return chosen;
  if (entry.fileName !== undefined) {
    const typed = plain(entry.text) ? guessMode(entry.text) : null;
    return typed && typed !== DEFAULT_MODE ? typed : guessFileMode(entry.fileName);
  }
  if (entry.link && !plain(entry.text)) return "notion";
  return guessMode(entry.text);
}
