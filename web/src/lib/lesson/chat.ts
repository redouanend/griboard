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

// S13w: a reaction is said only when it fits what was said. A sentence too short, cut (it ends
// on a word that calls for more) or only noise: no cached reaction (the answer comes directly).
const NOISE = /^((euh|heu|hum|hm+|mm+h?|ah|oh|bah|ben|bon|hein|eh|he) ?)+\??$/;
const UNFINISHED = / (le|la|les|l|un|une|des|du|de|d|que|qu|et|mais|ou|donc|car|parce|si|a|au|aux|en|pour|par|avec|sur|dans|est|c|ce|cette|ces|mon|ton|son|je|j|tu|il|elle|on|ne|n|qui|quand|comme)$/;

// SN1 (« savoir se taire »): the student only acknowledges (« ok d'accord », « ah oui je
// vois », « merci c'est bon »): nothing important was said, so no cached reaction is said
const ACK_WORD = "ok|okay|oki|d accord|dac|oui|ouais|ouai|non|nan|si|voila|c est bon|ca marche|ca va|je vois|j ai compris|compris|super|cool|merci|bien|tres bien|parfait|ah|oh|bon|ben|euh|hum|mm+h?";
const ACK = new RegExp(`^((${ACK_WORD}) ?)+$`);

const ASKS = /(^| )(pourquoi|comment|quoi|quel|quelle|quels|quelles|combien|ou|d ou|est ce que|qu est ce|c est quoi|quand|a quoi|ca veut dire|ca sert|sur quoi)( |$)|\?/;
const LOST_BEFORE_MAX = 6; // « non mais attends j'ai toujours… »
const LOST_AFTER_MAX = 4; // « … à cette étape », « … ce que tu dis »

/** S13zd: the sentence says it does not understand and nothing else (no question in it, a few
 * words at most around « je comprends pas »). */
export function onlyLost(t: string, found: RegExpExecArray): boolean {
  if (ASKS.test(t)) return false;
  const count = (s: string) => s.trim().split(" ").filter(Boolean).length;
  return count(t.slice(0, found.index)) <= LOST_BEFORE_MAX && count(t.slice(found.index + found[0].length)) <= LOST_AFTER_MAX;
}

/** The reaction said at once (≤ 0.5 s, from the tutor's cache) while the model answers; null:
 * none fits for sure (S13w: never « Bonne question » by default). */
export function reactionTo(text: string): Situation | null {
  const t = plain(text).trim();
  if (!t || NOISE.test(t)) return null;
  if (ACK.test(t.replace(/[.,!…]+/g, " ").replace(/\s+/g, " ").trim())) return null; // SN1
  // S13zd: « autrement » only when the whole sentence says « I do not understand »: with a
  // precise question after it (« je comprends pas d'où vient la formule », « j'ai pas compris,
  // l'exercice porte sur quoi »), the neutral « D'accord… », « Je t'écoute… »
  const lost = LOST.exec(t);
  if (lost) return onlyLost(t, lost) ? "autrement" : "ecoute";
  if (DISAGREE.test(t)) return "voyons";
  const body = t.replace(/ ?\?$/, "");
  const words = body.split(" ").length;
  if (UNFINISHED.test(` ${body}`)) return null; // a sentence cut
  if (QUESTION.test(t)) return words >= 3 ? "bonne_question" : null;
  return words >= 4 ? "ecoute" : null; // a remark
}

/** S13zf: a reaction is said at once for `text` (the voice on): the API is told, and the model's
 * own welcome (« Bonne question ! ») is not said after it: one welcome per intervention. */
export function reactsAtOnce(text: string, voiceOn: boolean): boolean {
  return voiceOn && !smallTalk(text) && reactionTo(text) !== null;
}

/** S13k2: the model chose by itself to explain another way (form `autrement` of an
 * intervention). « D'accord, je te l'explique autrement… » belongs to the student who asked for
 * it (the button, or a sentence that says « je ne comprends pas »: then `said` is "autrement"
 * and it was already said at once). Here: nothing more when a reaction was already said
 * (`said`), else the neutral « D'accord… ». Never "autrement". */
export function otherWayReaction(said: Situation | null): Situation | null {
  return said ? null : "ecoute";
}

const OPENING = (s: string) => plain(s).split(" ").filter(Boolean).slice(0, 2).join(" ");
/** S13w: `sentence` starts like the reaction just said (« Bonne question » twice). */
export function repeatsReaction(reaction: string, sentence: string): boolean {
  const r = OPENING(reaction);
  return !!r && r.split(" ").length === 2 && OPENING(sentence) === r;
}

/** S13r: the lesson's speed one notch lower (« plus lentement »), never below 0.75. */
export function slower(speed: number, speeds: readonly number[]): number {
  const lower = speeds.filter((s) => s < speed && s >= 0.75);
  return lower.length ? Math.max(...lower) : speed;
}
