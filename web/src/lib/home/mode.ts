// S14: the mode of a lesson guessed on the home page, from what the student types or drops.
// Simple rules, no model: the bubble of the guessed mode lights up, a click changes it (and a
// mode chosen by hand is kept until the field is emptied).
import type { LiveRequest } from "@/lib/lesson/live";

export type Mode = LiveRequest["mode"];

/** `hint`: the grey text of the field, which says what each mode does (Redouane, 15/12). */
export const MODES: readonly { value: Mode; label: string; hint: string }[] = [
  {
    value: "notion",
    label: "Une notion",
    hint: "Une notion à comprendre, au tableau : « les dérivées », « la circulation du sang (5e) »…",
  },
  {
    value: "exercise",
    label: "Un exercice",
    hint: "Colle ton énoncé ou prends-le en photo : on le résout ensemble, pas à pas…",
  },
  {
    value: "exam",
    label: "Un cours",
    hint: "Dépose ton cours (PDF, photos, notes) ou écris le chapitre : je fais le plan et on avance notion par notion…",
  },
];

export function hintOf(mode: Mode): string {
  return (MODES.find((m) => m.value === mode) ?? MODES[0]).hint;
}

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

// C2 (trial of 09/12: « Isole x dans 4x+3 » was a notion): the verbs of an exercise said as an
// order or an infinitive. Some are also nouns (« la dérive des continents », « la trace d'une
// matrice ») or a method asked. 09/12: résout, trouve, cherche, prouve, établis, applique,
// représente, construis, étudie, estime, évalue, indique, réponds, rédige were missing
// (« comment trouver » or « la preuve » stay notions) (« comment factoriser ») : not counted after such a word.
const TASK_VERBS = /\b(isole|isoler|isolez|simplifie|simplifier|simplifiez|developpe|developper|developpez|factorise|factoriser|factorisez|derive|deriver|derivez|integre|integrer|integrez|trace|tracer|tracez|encadre|encadrer|encadrez|compare|comparer|comparez|verifie|verifier|verifiez|exprime|exprimer|exprimez|convertis|convertir|convertissez|complete|completer|completez|equilibre|equilibrer|equilibrez|conjugue|conjuguer|conjuguez|traduis|traduire|traduisez|resout|resolve|resous|trouve|trouver|trouvez|cherche|chercher|cherchez|prouve|prouver|prouvez|etablis|etablir|etablissez|applique|appliquer|appliquez|represente|representer|representez|construis|construire|construisez|etudie|etudier|etudiez|estime|estimer|estimez|evalue|evaluer|evaluez|indique|indiquer|indiquez|reponds|repondre|repondez|redige|rediger|redigez)\b/g;
const NOT_AN_ORDER = /(^|[\s'])(la|le|les|l|un|une|sa|son|ses|ta|ton|du|de|des|d|ce|cette|comment|savoir|apprendre a|pour|quoi|est)[\s']$/;
function asksATask(t: string): boolean {
  for (const m of t.matchAll(TASK_VERBS)) {
    if (!NOT_AN_ORDER.test(t.slice(0, m.index))) return true;
  }
  return false;
}
// an expression with a letter and operations: « 4x+3 », « 2a-b », « x^2 - 4 », « a+b »
const EXPRESSION = /(\d[a-z]\b\s*[-+*/^]\s*[\da-z(]|\b[a-z]\s*[-+*/^]\s*\d|\b[a-z]\s*[+*^]\s*[a-z]\b|\d\s*[-+*/]\s*\d*[a-z]\b(?!['\w]))/;

// R35 (essai de 19 h, point 1): the form of an explanation (« avec des schémas », « en
// dessinant », « trace des schémas ») is no exercise: taken out before the mode is guessed
const DRAWINGS = "(?:schemas?|dessins?|croquis|figures?|illustrations?|diagrammes?|graphiques?|images?)";
const FORM = new RegExp(`(?:\\b(?:avec|en|par) (?:des |un |une |plein de |quelques )?${DRAWINGS}\\b|\\ben (?:dessinant|schematisant|illustrant|tracant)\\b|\\b(?:fais|fait|faire|dessine|dessiner|trace|tracer|montre|ajoute|mets)(?:-moi| moi)? (?:des |un |une |le |les )?${DRAWINGS}\\b)`, "g");
/** The request without the form of its explanation. */
export function withoutForm(text: string): string {
  return plain(text).replace(FORM, " ").replace(/\s+/g, " ").replace(/^[\s,;]+|[\s,;]+$/g, "");
}

/** The mode guessed from a typed (or pasted) text. */
export function guessMode(text: string): Mode {
  const t = withoutForm(text);
  if (!t) return DEFAULT_MODE;
  if (STARTS_AS_EXERCISE.test(t)) return "exercise";
  if (EXAM.test(t)) return "exam";
  if (EXERCISE_WORDS.test(t) || asksATask(t) || EXPRESSION.test(t) || QUANTITY.test(t) || EQUATION.test(t) || NUMBERED.test(t) || t.length >= LONG_TEXT) return "exercise";
  return "notion";
}

const EXAM_FILE = /(^|[^a-z])(examen|exam|partiel|partiels|annale|annales|sujet|ds|controle|interro|bac|brevet|concours|rattrapage)([^a-z]|$)/;
const COURSE_FILE = /(^|[^a-z])(cours|chapitre|lecon|poly|polycopie|slides|diapo|diapos|diaporama|resume|fiche|cm)([^a-z]|$)/;
const SLIDES = /\.(pptx?|key|odp)$/;

/** R22 (B3): a PDF of this many pages or more, named as a course, is a course (« Un cours »). */
export const COURSE_PAGES = 4;

/** The mode guessed from the name of a file dropped or picked: a subject of exam, a course
 * (slides, chapter), otherwise an exercise (the photo of a statement is the usual case).
 * R22 (B3): a file named as a course **and** of several pages (slides, or a PDF of
 * `COURSE_PAGES` pages or more: `pages`, counted in the browser) opens « Un cours »; a short
 * one (or of unknown length) stays « Une notion ». Rules only, no model. */
export function guessFileMode(name: string, pages?: number | null): Mode {
  const n = plain(name);
  if (EXAM_FILE.test(n)) return "exam";
  if (COURSE_FILE.test(n)) return SLIDES.test(n) || (pages ?? 0) >= COURSE_PAGES ? "exam" : "notion";
  if (SLIDES.test(n)) return "notion";
  return "exercise";
}

/** What the field holds when the mode is guessed. */
export interface Entry {
  text: string;
  fileName?: string; // a file dropped or picked
  pages?: number | null; // R22: the pages of that file (a PDF), null when unknown
  link?: boolean; // a link given instead of a text
}

/** The mode shown: the one chosen by hand, else guessed (the file first, then the text; a
 * link alone is a course to explain). */
export function modeOf(entry: Entry, chosen: Mode | null): Mode {
  if (chosen) return chosen;
  if (entry.fileName !== undefined) {
    const typed = plain(entry.text) ? guessMode(entry.text) : null;
    return typed && typed !== DEFAULT_MODE ? typed : guessFileMode(entry.fileName, entry.pages);
  }
  if (entry.link && !plain(entry.text)) return "notion";
  return guessMode(entry.text);
}
