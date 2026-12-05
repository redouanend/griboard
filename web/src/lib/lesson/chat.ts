// S13r: a conversation, like a voice assistant: « tu m'entends ? » gets « Oui, je t'entends ! »
// at once, without the model. The small talk of a lesson (heard, wait, repeat, slower, thanks)
// is answered by a cached phrase of the tutor; anything else gets an immediate reaction
// (« Bonne question… » for a question, « D'accord… » otherwise) while the model answers.
import type { Situation } from "./tutors";

export type SmallTalk = "entendu" | "attends" | "repete" | "lentement" | "merci";

const plain = (s: string) =>
  s
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[’']/g, " ")
    .replace(/[^a-z0-9?]+/g, " ")
    .replace(/\s+/g, " ")
    .trim();

// whole utterance (a few words around are allowed: « allô, tu m'entends ? »)
const TALK: [SmallTalk, RegExp][] = [
  ["entendu", /^(allo |he |eh |dis |alors )?(est ce que )?(tu m entends|tu m ecoutes|vous m entendez|tu es la|t es la|allo)( bien| la)?( \?)?$/],
  ["repete", /^(tu peux |vous pouvez |peux tu )?(repete|repeter|repetez|redis|redire)( (ca|la phrase|s il te plait|stp))*( \?)?$|^(pardon|quoi|hein|comment) ?\?$/],
  ["lentement", /^(tu peux |peux tu )?(parle |va |aller )?(plus )?(lentement|doucement|moins vite)( (s il te plait|stp))?( \?)?$|^(tu vas|tu parles|c est) trop vite$/],
  ["attends", /^(attends|attend|attendez|une seconde|une minute|stop|pause|deux secondes|attends deux secondes)( (s il te plait|stp|un peu))?$/],
  ["merci", /^(merci|merci beaucoup|merci bien|ok merci|d accord merci|super merci)( (c est clair|j ai compris))?$/],
];

/** The small talk said (answered without the model), or null. */
export function smallTalk(text: string): SmallTalk | null {
  const t = plain(text);
  if (!t || t.split(" ").length > 8) return null;
  for (const [kind, re] of TALK) if (re.test(t)) return kind;
  return null;
}

const QUESTION = /\?|^(pourquoi|comment|c est quoi|qu est ce|quel|quelle|quels|quelles|est ce que|combien|ou |quand|a quoi|ca veut dire)/;

// S13s: « je comprends pas » (the tutor will explain otherwise), a disagreement (« mais non »,
// « c'est faux », « je suis pas d'accord »): their own reaction, chosen in the browser at once
const LOST = /(je |j )?(ne )?(comprends|comprend|capte|pige|suis perdu|vois pas)( (pas|rien|plus))|(pas|rien) compris|je suis perdue?|c est pas clair|j y arrive pas/;
const DISAGREE = /^(mais )?(non|nan)( |$)|c est faux|c est pas (ca|vrai|juste)|pas d accord|tu (t es trompe|te trompes)|il y a une erreur|je crois pas|je pense pas/;

/** The reaction said at once (≤ 0.5 s, from the tutor's cache) while the model answers. */
export function reactionTo(text: string): Situation {
  const t = plain(text);
  if (LOST.test(t)) return "autrement";
  if (DISAGREE.test(t)) return "voyons";
  return QUESTION.test(t) ? "bonne_question" : "ecoute";
}

/** S13r: the lesson's speed one notch lower (« plus lentement »), never below 0.75. */
export function slower(speed: number, speeds: readonly number[]): number {
  const lower = speeds.filter((s) => s < speed && s >= 0.75);
  return lower.length ? Math.max(...lower) : speed;
}
