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
