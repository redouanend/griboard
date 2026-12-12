// SN4: the end of the student's speech, adaptive. The silence that ends it is longer when the
// sentence visibly goes on (a linking word, a hesitation, a question just opened, a result
// still provisional that ends on a word cut), shorter when it is clearly over (a closed answer
// or a whole question, in a result the recognition made final). The three delays are tunable
// (localStorage `griboard.finparole`, or `npm run micro:rejeu -- <file> --fin=500,1300,2000`).
// A sentence clearly over never waits longer than before SN4 (`speechEndMs`, S13x).
import { SPEECH_END_LONG_MS, SPEECH_END_MS, speechEndMs } from "./interrupt";
import { cleanOrder, matchOrder, ORDER_OPEN_MS, orderOpen } from "./orders";

export interface EndTuning {
  doneMs: number; // the sentence is clearly over
  baseMs: number; // nothing says either way (S13x: 1.3 s)
  openMs: number; // the sentence visibly goes on
}
export const DEFAULT_END_TUNING: EndTuning = { doneMs: 500, baseMs: SPEECH_END_MS, openMs: SPEECH_END_LONG_MS };
export const END_TUNING_KEY = "griboard.finparole";
const BOUNDS: Record<keyof EndTuning, [number, number]> = { doneMs: [200, 1300], baseMs: [700, 2500], openMs: [1000, 4000] };

/** The delays from raw values: one out of its bounds (or unreadable) keeps its default; they
 * stay ordered (done ≤ base ≤ open). */
export function endTuningOf(raw: unknown): EndTuning {
  const got = (raw && typeof raw === "object" ? raw : {}) as Partial<Record<keyof EndTuning, unknown>>;
  const pick = (k: keyof EndTuning) => {
    const v = got[k];
    return typeof v === "number" && Number.isFinite(v) && v >= BOUNDS[k][0] && v <= BOUNDS[k][1] ? v : DEFAULT_END_TUNING[k];
  };
  const baseMs = pick("baseMs");
  return { doneMs: Math.min(pick("doneMs"), baseMs), baseMs, openMs: Math.max(pick("openMs"), baseMs) };
}

/** `--fin=500,1300,2000` (replay) : done, base, open. */
export function parseEndTuning(arg: string | undefined | null): EndTuning {
  const [doneMs, baseMs, openMs] = (arg ?? "").split(",").map((v) => (v.trim() ? Number(v) : NaN));
  return endTuningOf({ doneMs, baseMs, openMs });
}

export function readEndTuning(store: Pick<Storage, "getItem"> | null = typeof localStorage === "undefined" ? null : localStorage): EndTuning {
  try {
    return endTuningOf(JSON.parse(store?.getItem(END_TUNING_KEY) ?? "null"));
  } catch {
    return { ...DEFAULT_END_TUNING };
  }
}

export type EndWhy = "finie" | "ouverte" | "neutre";
export interface EndDecision {
  ms: number;
  why: EndWhy;
}

const norm = (t: string) =>
  t.toLocaleLowerCase("fr").normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, " ").trim();

// a hesitation or a filler at the end: the student is looking for the words
const HESITATION = /(^|\s)(euh+|heu+|hum+|hmm+|ben|bah|bon ben|enfin|c est a dire|comment dire|je sais plus|attends|genre|en fait|du coup|alors|donc)$/;
// a question just opened, its object not said yet (the rising tone the recognition does not give)
const OPEN_QUESTION = /(^|\s)(est ce que|qu est ce que|qu est ce qui|c est quoi|ca veut dire|pourquoi|comment|combien|quel|quelle|quels|quelles|ou est|a quoi)( (le|la|les|l|un|une|des|du|de|d|ce|cette|ces|on|tu|il|elle|ca|c))?$/;
// closed answers: said whole, nothing follows
const CLOSED = [
  "oui", "ouais", "non", "ok", "d accord", "c est bon", "c est clair", "c est plus clair", "j ai compris", "compris", "merci",
  "je sais pas", "je ne sais pas", "aucune idee", "on continue", "continue", "vas y", "on reprend", "suivant", "stop",
  "repete", "tu peux repeter", "plus lentement", "explique autrement", "explique moi autrement",
  "je suis perdu", "je suis perdue", "je crois avoir compris", "je saurais le refaire",
];
const NUMBER_WORDS = "zero|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix|onze|douze|treize|quatorze|quinze|seize|vingt|trente|quarante|cinquante|soixante|cent|mille|demi|virgule|moins";
// a number alone, with at most a unit (« douze », « 3 5 », « 42 metres », « moins deux »)
const NUMBER = new RegExp(`^(c est |ca fait |ca donne )?((\\d+|${NUMBER_WORDS}) ?)+( [a-z]{1,12}){0,2}$`);
const CHOICE = /^(la |le |reponse |la reponse )?([a-d]|premiere|deuxieme|troisieme|quatrieme|premier|dernier|derniere)$/;
const QUESTION_START = /^(pourquoi|comment|combien|est ce que|qu est ce que|c est quoi|quel|quelle|quels|quelles|tu peux|peux tu|on peut|a quoi|d ou)\b/;

/** The silence that ends the speech, from the words heard so far. `final`: the recognition
 * made every result final (it heard the end of an utterance); a provisional result is never
 * « clearly over ». `answer` (S13zd): an answer is awaited: never longer than the base. */
export function speechEnd(heard: string, opts: { final?: boolean; answer?: boolean; tuning?: EndTuning } = {}): EndDecision {
  const tuning = opts.tuning ?? DEFAULT_END_TUNING;
  const raw = heard.trim();
  if (!raw) return { ms: tuning.baseMs, why: "neutre" };
  // R33: an order to move in the lesson not finished (« retourne à l'étape »): its end awaited
  if (orderOpen(raw)) return { ms: Math.max(ORDER_OPEN_MS, tuning.openMs), why: "ouverte" };
  // R33: a whole order to move is over (« retourne à l'étape un » ended on « un », an article:
  // it waited 2 s); « recommence » alone may still become « recommence à l'étape 2 »; « attends »
  // often goes on (« attends, j'ai une question »): as before
  const move = matchOrder(raw)?.ordre;
  if ((move === "etape" || move === "precedente" || move === "suivante") && !/^(?:on )?recommencer?$/.test(cleanOrder(raw)))
    return { ms: tuning.doneMs, why: "finie" };
  const t = norm(raw);
  // an answer awaited: « je sais pas » is whole (S13zd), even if it ends on a word that calls for more
  if (opts.final && opts.answer && CLOSED.includes(t)) return { ms: tuning.doneMs, why: "finie" };
  const cutWord = /[-–—…]$|\.\.\.$/.test(raw);
  const open = cutWord || speechEndMs(raw) > SPEECH_END_MS || HESITATION.test(t) || OPEN_QUESTION.test(t);
  if (open) return { ms: opts.answer ? tuning.baseMs : tuning.openMs, why: "ouverte" };
  const words = t.split(" ").length;
  const whole =
    CLOSED.includes(t) || NUMBER.test(t) || CHOICE.test(t)
    || (words >= 4 && (/[?.!]$/.test(raw) || QUESTION_START.test(t)));
  if (opts.final && whole) return { ms: tuning.doneMs, why: "finie" };
  return { ms: tuning.baseMs, why: "neutre" };
}
