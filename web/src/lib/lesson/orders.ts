// R19 (DECISIONS 11/12 02 h 10): the simple orders carried out by the code, without the model.
// A sentence is an order only when the WHOLE sentence, cleaned (lower case, no accents nor
// punctuation, politeness and hesitation taken out), is one of the orders, in 6 words at most.
// The same list as `api/app/generation/orders.py`, tested on the same table of cases
// (`api/tests/fixtures/ordres.json`). Acted on the final words only (or the text typed). Pure.

import type { Situation } from "./tutors";

export type OrderName =
  | "effacer_tableau" | "effacer_schema" | "remettre" | "ralentir" | "accelerer" | "pause" | "reprendre"
  | "etape" | "suivante" | "precedente" | "repeter" | "plein_ecran" | "sous_titres";

export interface Order {
  ordre: OrderName;
  etape?: number; // « recommence l'étape N »; 0: the step being played
  valeur?: "oui" | "non"; // full screen, subtitles
}

export const MAX_WORDS = 6;
/** The sentence said leaves the bar this long after the action. */
export const HEARD_AFTER_ACTION_MS = 1500;
/** ... and stays this long when nothing was done or the tutor did not understand. */
export const HEARD_LINGER_MS = 6000;
/** « remets » this soon after a direct order: counted (maybe a false positive). */
export const UNDO_WINDOW_MS = 10_000;

const FILLERS = [
  "est ce que tu pourrais", "est ce que tu peux", "s il vous plait", "s il te plait", "s te plait", "si te plait",
  "tu pourrais", "pourrais tu", "vous pouvez", "pouvez vous", "c est bon", "tu peux", "peux tu", "d accord", "vas y",
  "allez y", "un peu", "stp", "svp", "euhh", "euh", "heu", "hum", "hmm", "bon", "ben", "bah", "allez", "merci",
  "okay", "ok", "alors", "please", "oh", "ah", "dis", "hey", "maintenant", "lea", "hugo", "ines", "samuel", "gribou",
];

const NUMBERS: Record<string, number> = {
  un: 1, une: 1, deux: 2, trois: 3, quatre: 4, cinq: 5, six: 6, sept: 7, huit: 8, neuf: 9, dix: 10,
  premiere: 1, premier: 1, "1ere": 1, "1er": 1, deuxieme: 2, seconde: 2, second: 2, "2e": 2, "2eme": 2,
  troisieme: 3, "3e": 3, "3eme": 3, quatrieme: 4, "4e": 4, "4eme": 4, cinquieme: 5, "5e": 5, "5eme": 5,
  sixieme: 6, "6e": 6, "6eme": 6, septieme: 7, "7e": 7, huitieme: 8, "8e": 8, neuvieme: 9, "9e": 9, dixieme: 10, "10e": 10,
};
const NUM = String.raw`(?:\d{1,2}|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix)`;
const ORD = "(?:premiere|premier|1ere|1er|deuxieme|seconde|second|2e|2eme|troisieme|3e|3eme|quatrieme|4e|4eme|cinquieme|5e|5eme|sixieme|6e|6eme|septieme|7e|huitieme|8e|neuvieme|9e|dixieme|10e)";
const GO = "(?:recommence|recommencer|reprends|reprend|refais|refaire|retourne|retourner|reviens|revenir|va|vas|aller|on reprend|on recommence|on retourne|on revient|on va|repars)";

// the same patterns, in the same order, as orders.py
const PATTERNS: [OrderName, "" | "oui" | "non", string][] = [
  ["effacer_schema", "", "(?:efface|effacer|effaces|enleve|enlever|retire|retirer)(?: moi| nous)? (?:le|la|ce|cette|ton|ta) (?:schema|dessin|figure|graphique|croquis)"],
  ["effacer_tableau", "", "(?:efface|effacer|effaces)(?: moi| nous)?(?: tout| ca| tout ca| le tableau| tout le tableau| le tableau entier| ton tableau)?|(?:nettoie|nettoyer|vide|vider)(?: moi| nous)? (?:le|ton|tout le) tableau|on efface(?: tout| le tableau| tout le tableau)?"],
  ["sous_titres", "non", "(?:enleve|enlever|retire|retirer|cache|cacher|coupe|couper|desactive|desactiver|supprime|vire)(?: les| des)? sous titres?|(?:pas de|sans) sous titres?|sous titres? non"],
  ["sous_titres", "oui", "(?:(?:mets|met|remets|affiche|afficher|active|activer|montre)(?: les| des)? )?sous titres?(?: oui)?"],
  ["plein_ecran", "non", "(?:quitte|quitter|sors|sortir|enleve|enlever|retire|ferme|desactive|coupe)(?: le| du)? plein ecran|pas de plein ecran|plein ecran non"],
  ["plein_ecran", "oui", "(?:(?:mets|met|passe|passer|active|activer|ouvre)(?: le| en)? )?(?:en )?plein ecran"],
  ["etape", "", `${GO}(?: a| au)?(?: l| la)? etape ${NUM}(?: depuis le debut| du debut)?|${GO}(?: a| au)? la ${ORD} etape(?: depuis le debut| du debut)?|(?:recommence|recommencer|refais|refaire|reprends|reprend)(?: l| cette| la meme) etape(?: depuis le debut| du debut)?|(?:recommence|recommencer)(?: depuis le debut| du debut)?`],
  ["precedente", "", "(?:(?:reviens|revenir|retourne|retourner|va|vas|on revient|on retourne|repasse|recule)(?: a)?(?: l| la)? (?:etape precedente|etape d avant|precedente))|etape precedente|l etape d avant|precedent|precedente"],
  ["suivante", "", "(?:(?:passe|passons|passer|on passe|va|vas|aller|allons|on va)(?: a)?(?: l| la)? (?:etape suivante|suite|suivante))|etape suivante|suivant|suivante|la suite"],
  ["remettre", "", "(?:remets|remet|remettre|remettez|annule|annuler|annulez|defais|defaire)(?: le| la| les| ca| tout| moi ca| le tableau| comme avant| tout comme avant| ce que tu as efface)?"],
  ["ralentir", "", "ralentis|ralentir|ralentit|ralentissez|(?:parle |va |vas |explique )?(?:plus (?:lentement|doucement|lent)|moins vite|lentement|doucement)|(?:tu )?(?:vas|va|parles|parle) trop vite|trop vite"],
  ["accelerer", "", "accelere|accelerer|accelerez|(?:parle |va |vas |explique )?(?:plus vite|plus rapidement|plus rapide|moins lentement)|(?:tu )?(?:vas|va|parles|parle) trop lentement|trop lent|trop lentement"],
  ["pause", "", "pause|stop|arrete|arrete toi|arretez|attends|attend|attendez|(?:fais|faites|on fait|mets|met) (?:une |en )?pause|mets toi en pause|une seconde|deux secondes|une minute"],
  ["reprendre", "", "reprends|reprend|reprendre|reprenez|continue|continuer|continuez|on reprend|on continue|on y va|tu continues"],
  ["repeter", "", "repete|repeter|repetes|repetez|redis|redire|redis le|redis ca|repete ca|repete le|repete la phrase|repete la derniere phrase|encore une fois|une autre fois"],
];
const COMPILED = PATTERNS.map(([name, value, src]) => [name, value, new RegExp(`^(?:${src})$`)] as const);

/** Lower case, no accents nor punctuation, no politeness nor hesitation words. */
export function cleanOrder(text: string): string {
  const low = (text ?? "").toLowerCase().replace(/œ/g, "oe").normalize("NFD").replace(/[̀-ͯ]/g, "");
  let padded = ` ${low.replace(/[^a-z0-9]+/g, " ").trim().replace(/\s+/g, " ")} `;
  for (const filler of FILLERS) while (padded.includes(` ${filler} `)) padded = padded.replace(` ${filler} `, " ");
  return padded.trim().replace(/\s+/g, " ");
}

const numberOf = (word: string): number | undefined => (/^\d+$/.test(word) ? Number(word) : NUMBERS[word]);

/** The order the whole sentence gives, or null (sent to the tutor's decision as before). */
export function matchOrder(text: string): Order | null {
  const words = cleanOrder(text);
  if (!words || words.split(" ").length > MAX_WORDS) return null;
  for (const [name, value, re] of COMPILED) {
    if (!re.test(words)) continue;
    const out: Order = { ordre: name };
    if (name === "etape") out.etape = words.split(" ").map(numberOf).find((n) => n !== undefined) ?? 0;
    if (value) out.valeur = value;
    return out;
  }
  return null;
}

/** The orders that need the API's answer before they are carried out (the plan, its steps). */
export const needsApi = (o: Order): boolean => o.ordre === "etape" || o.ordre === "precedente" || o.ordre === "suivante";

/** The cached phrase confirming an order, in the tutor's voice (config/tuteurs.toml). */
export const CONFIRM: Record<OrderName, Situation> = {
  effacer_tableau: "efface",
  effacer_schema: "efface",
  remettre: "remets",
  ralentir: "lentement",
  accelerer: "accelere",
  pause: "pause",
  reprendre: "continue",
  etape: "retour",
  precedente: "retour",
  suivante: "suivante",
  repeter: "repete",
  plein_ecran: "fait",
  sous_titres: "fait",
};
/** The same confirmation written, when the voice is off or its phrase did not come. */
export const CONFIRM_TEXT: Record<OrderName, string> = {
  effacer_tableau: "C'est effacé.",
  effacer_schema: "C'est effacé.",
  remettre: "Je remets.",
  ralentir: "Je ralentis.",
  accelerer: "J'accélère.",
  pause: "D'accord, je fais une pause.",
  reprendre: "Je reprends.",
  etape: "On y retourne.",
  precedente: "On revient à l'étape d'avant.",
  suivante: "On passe à la suite.",
  repeter: "Je répète.",
  plein_ecran: "C'est fait.",
  sous_titres: "C'est fait.",
};

/** D4 (DECISIONS 11/12 03 h 35): the browser refuses the full screen without a gesture. Said
 * at the microphone, « plein écran » no longer tries it: the tutor says this cached phrase and
 * the full-screen button blinks FULLSCREEN_BLINK_MS. Typed then sent by Entrée (a gesture), the
 * order works as before. Leaving the full screen needs no gesture: always carried out. */
export const FULLSCREEN_CLICK: { key: Situation; text: string } = { key: "plein_ecran", text: "Clique ici pour le plein écran." };
export const FULLSCREEN_BLINK_MS = 3000;

/** D4: the order « plein écran » must ask for a click (said, to enter the full screen). */
export const fullscreenNeedsClick = (want: boolean, isOn: boolean, typed: boolean): boolean => want && !isOn && !typed;

/** The id of the last drawing shown (a figure first, else a drawing outside a figure), not
 * erased: « efface le schéma ». */
export function schemaId(els: readonly { id: string; draw: number; erase: number; isAsk?: boolean; el: unknown }[], wiped: readonly string[]): string | null {
  const shown = els.filter((e) => e.draw > 0 && e.erase < 1 && !e.isAsk && !wiped.includes(e.id) && !e.id.startsWith("g_prog"));
  const type = (e: (typeof shown)[number]) => String((e.el as { type?: unknown } | null)?.type ?? "");
  const inside = (e: (typeof shown)[number]) => typeof (e.el as { in?: unknown } | null)?.in === "string";
  const figure = [...shown].reverse().find((e) => type(e) === "figure");
  if (figure) return figure.id;
  const words = new Set(["text", "math", "list", "table", "note", "question", ""]);
  return [...shown].reverse().find((e) => !inside(e) && !words.has(type(e)))?.id ?? null;
}

/** How long the sentence said stays in the bar once the answer came. */
export function heardFor(done: boolean): number {
  return done ? HEARD_AFTER_ACTION_MS : HEARD_LINGER_MS;
}

/** The clock of the orders (ms): the time to the action, « remets » 10 s after an order. */
export const orderClock = (): number => performance.now();
