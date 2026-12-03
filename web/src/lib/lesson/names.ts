// S13i: the student's first name is checked before it is said or written (same lists as
// api/app/safety/names.py): a forbidden name, an insult or a sexual word, in any variant
// (capitals, accents, digits for letters, spaces in between), is never said nor written.
import { NAME_MAX } from "./settings";

const INSIDE = [
  "hitler", "himmler", "goebbels", "mussolini", "pinochet", "benladen", "binladen",
  "polpot", "eichmann", "mengele", "petain", "nigger", "nigga", "negre", "pedophile",
  "pedophil", "salope", "connard", "connasse", "encule", "enculer", "batard", "putain",
  "pouffiasse", "tapette", "fiotte", "bougnoul", "youpin", "terroriste", "jihadist",
  "fuck", "motherfuck", "asshole", "bitch", "whore", "pussy", "faggot", "retard",
  "porno", "masturb", "sodomi", "penis", "vagin", "branleur", "branlette", "suceur",
];
const WORDS = new Set([
  "nazi", "nazis", "ss", "kkk", "isis", "daech", "daesh", "staline", "stalin", "lenine",
  "pute", "putes", "pd", "fdp", "ntm", "tg", "merde", "bite", "chatte", "cul", "sexe",
  "sex", "porn", "con", "conne", "cons", "nique", "niquer", "zizi", "teub", "shit",
  "slut", "dick", "cock", "cunt", "twat", "fag", "nazie", "facho", "negro", "anus",
]);
const LEET: Record<string, string> = { "0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", $: "s", "!": "i", "|": "i" };
const ALLOWED = /^\p{L}+(?:[ '\-’]\p{L}+)*$/u;

const plain = (s: string) =>
  s.toLowerCase().replace(/[0-9@$!|]/g, (c) => LEET[c] ?? c).normalize("NFKD").replace(/\p{M}/gu, "");

export function blockedName(raw: string): boolean {
  const p = plain(raw);
  const squeezed = p.replace(/[^a-z]/g, "");
  if (INSIDE.some((w) => squeezed.includes(w))) return true;
  return (p.match(/[a-z]+/g) ?? []).some((w) => WORDS.has(w)) || WORDS.has(squeezed);
}

/** The name to say and write, and whether it was refused (an empty name is not). */
export function checkName(raw: string): { name: string; refused: boolean } {
  const name = raw.split(/\s+/).filter(Boolean).join(" ");
  if (!name) return { name: "", refused: false };
  if (name.length > NAME_MAX || !ALLOWED.test(name) || blockedName(name)) return { name: "", refused: true };
  return { name, refused: false };
}

export const NAME_REFUSED = "Mets ton vrai prénom (des lettres seulement) : le tuteur dira simplement « Bonjour ! ».";
