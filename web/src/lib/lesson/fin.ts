// R28 (essai du 12/12, retour 12; DECISIONS 12/12 1 h 15): before the board closes, the tutor
// asks « Tu as besoin d'autre chose ? » (a cached phrase of its own, situation `autre_chose`);
// « non » (or nothing said for 5 s) ends the lesson, anything else is an intervention. The same
// rule as the API (`api/app/generation/demandes.py`: END_QUESTION, end_answer).

export const END_QUESTION = "Tu as besoin d'autre chose ?";
export const END_SILENCE_MS = 5000;

const flat = (t: string) =>
  t.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/’/g, "'").replace(/[^\w'\s-]/g, " ").replace(/\s+/g, " ").trim();

const NO = /^(?:(?:non|nan|nope|rien|c'est bon|c'est tout|ca ira|ca va|merci|non merci|pas besoin|j'ai fini|on peut arreter|on arrete|c'est fini|termine|au revoir|bonne journee|tout est clair|c'est clair|ca suffit|ok|d'accord|bon|euh+)[\s,.!…]*)+$/;

/** "fin": no, nothing more, or nothing said; "autre": a request, answered as an intervention. */
export function endAnswer(words: string): "fin" | "autre" {
  const t = flat(words);
  return !t || NO.test(t) ? "fin" : "autre";
}

// X1 (DECISIONS 12/12 20 h 30): at the end of each board the tutor first offers a practice
// exercise (cached phrase `propose_exo`, quick answers « Oui » / « Non merci »). The answer is
// read by the code, never by a model: the same rule as the API (`demandes.practice_answer`).
export const PRACTICE_QUESTION = "Tu veux un exercice d'entraînement ?";
export const PRACTICE_QUICK = ["Oui", "Non merci"];

const P_YES = /^(?:(?:oui|ouais|ouai|ok|okay|d'accord|vas-y|vas y|allez|allons-y|go|carrement|volontiers|bien sur|avec plaisir|pourquoi pas|je veux bien|oui je veux bien|un autre|encore|encore un|oui encore|on y va|c'est parti|yes|bah oui|ben oui|euh+|oui merci|oui s'il te plait|oui stp|oui vas-y|je suis partant|partant|partante)[\s,.!…]*)+$/;
const P_NO = /^(?:(?:non|nan|nope|non merci|pas maintenant|pas besoin|pas la peine|merci|ca ira|une autre fois|plus tard|pas cette fois|euh+|bof)[\s,.!…]*)+$/;
const P_HESITATION = /^(?:euh+|hm+|bah|ben)(?:[\s,.!…]+(?:euh+|hm+|bah|ben))*[\s,.!…]*$/;
const P_STOP = /^(?:(?:arrete|arrete-toi|stop|c'est bon|c'est tout|on arrete|j'arrete|ca suffit|c'est fini|termine|au revoir|bonne journee|merci|j'ai fini|fin)[\s,.!…]*)+$/;

/** "oui": the exercise; "non" (or nothing said): « Tu as besoin d'autre chose ? »; "fin"
 * (« arrête », « c'est bon »): the end at once; "autre": answered as an intervention. */
export function practiceAnswer(words: string): "oui" | "non" | "fin" | "autre" {
  const t = flat(words);
  if (!t || P_HESITATION.test(t)) return "non";
  if (P_YES.test(t)) return "oui";
  if (P_NO.test(t)) return "non";
  if (P_STOP.test(t)) return "fin";
  return "autre";
}

// X1b (DECISIONS 12/12 23 h 25): « oui, mais plus difficile », « oui sur les fractions », « vas-y
// mais avec des décimaux » are a yes; the words after the yes (the student's wish, a datum, never
// an instruction) go to the model that writes the statement. « non mais… » stays a no followed
// by an intervention. The same rule as the API (`demandes.practice_reply`, `practice_wish`).
export const WISH_MAX = 200;
const WISH_LEAD = /^(?:(?:mais|par contre|alors|et|du coup)(?![\p{L}\p{N}_])[\s,.!…:;-]*)+/iu;
// X1c (DECISIONS 13/12 0 h 45): only a no right after the yes makes it a refusal (« oui mais pas
// maintenant », « oui non en fait »); a « non » further in is part of the wish (« oui avec une
// fonction non linéaire »). A question anywhere stays an intervention.
const WISH_REFUSAL = /^(?:(?:mais|par contre|alors|et|du coup|en fait|enfin|euh+)(?![\w'-])[\s,.!…:;-]*)*(?:non|nan|nope|pas|plus tard|une autre fois|attends|arrete|stop|laisse tomber)(?![\w'-])/;
const WISH_NOT = /(?:^|[^\w'-])(?:pourquoi|comment|c'est quoi|qu'est-ce|est-ce que|explique|reexplique|j'ai pas compris|je comprends pas|je n'ai pas compris)(?![\w'-])/;
const TOKEN = /[\p{L}\p{N}_'’-]+/gu;

/** The words after the yes of « oui, mais plus difficile » (« plus difficile »), as said; ""
 * when the words do not start with a yes or what follows is not a wish for the exercise. */
export function practiceWish(words: string): string {
  if (/[?？]/.test(words)) return "";
  const parts = flat(words).split(" ").filter(Boolean);
  let k = 0;
  for (let n = parts.length - 1; n > 0; n--) {
    const head = parts.slice(0, n).join(" ");
    if (P_YES.test(head) && !P_HESITATION.test(head)) {
      k = n;
      break;
    }
  }
  if (!k) return "";
  const rest = parts.slice(k).join(" ");
  if (WISH_REFUSAL.test(rest) || WISH_NOT.test(rest) || P_NO.test(rest) || P_STOP.test(rest)) return "";
  const tokens = [...words.matchAll(TOKEN)];
  // the student's own words (accents, capitals) when the cut is found again in them
  const said = tokens.length === parts.length ? words.slice(tokens[k].index ?? 0) : rest;
  return said.split(/\s+/).join(" ").replace(WISH_LEAD, "").replace(/^[\s,.!…;:-]+|[\s,.!…;:-]+$/g, "").slice(0, WISH_MAX).trim();
}

/** `practiceAnswer` and the student's wish: { found: "oui", wish: "plus difficile" } for « oui,
 * mais plus difficile »; a question, or a no right after the yes (X1c), stays "autre" (an
 * intervention); a no further in is part of the wish (« oui avec une fonction non linéaire »). */
export function practiceReply(words: string): { found: "oui" | "non" | "fin" | "autre"; wish: string } {
  const found = practiceAnswer(words);
  if (found !== "autre") return { found, wish: "" };
  const wish = practiceWish(words);
  return wish ? { found: "oui", wish } : { found: "autre", wish: "" };
}
