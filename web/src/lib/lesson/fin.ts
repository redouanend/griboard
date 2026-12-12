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
