import { floor, playing } from "./floor";
// S11d: the four tutors (GET /api/voix/tuteurs), their phrases said in their voice
// (GET /api/voix/tuteurs/{id}/dire/{key}: the card preview, the relances), and the spoken start
// of a lesson « au fil » (« Voyons ça… », the statement, the plan) played while step 1 is
// written. Pure helpers here; the sound is one <audio> element (`playPhrase`).

export const SITUATIONS = [
  "bonne", "presque", "erreur", "ne_sais_pas", "indice", "solution", "prends_ton_temps", "reprendre", "voyons", "accueil", "tableau", "autrement", "question", "ecoute",
  // S13r: small talk answered without the model, and the reaction to a question
  "entendu", "attends", "repete", "lentement", "merci", "bonne_question",
  // R19: the confirmation of a direct order (carried out by the code, without the model)
  "efface", "remets", "accelere", "pause", "continue", "retour", "suivante", "fait",
  // F1: the immediate acknowledgement of an intervention, by its kind
  "accuse_question", "accuse_demande", "accuse_incompris",
  // D4: « plein écran » said at the microphone (the browser needs a click)
  "plein_ecran",
  // R25: « recommence la vallée »: the element named played again in place
  "recommence",
  // R28: « Tu as besoin d'autre chose ? » before the board closes
  "autre_chose",
  // V2/V3: the action done after the speech (« parler d'abord »), said by the code
  "fait_ecrire", "fait_retour", "fait_programme",
  // R33: an order to go back cut before its step (« retourne à l'étape »): « Quelle étape ? »
  "quelle_etape",
  // X1: a practice exercise offered at the end of each board (before « autre chose »)
  // R48: the board is finished (said on the « Au programme », its last line ticked)
  "programme_fini",
  "propose_exo",
  // X1c: a yes in « J'écoute » turns the lesson to « Je participe »: said before the statement
  "passe_participe",
  // Q7: said in a silence: the rest of the lesson not ready, an answer being prepared
  "transition", "prepare_reponse",
] as const;
export type Situation = (typeof SITUATIONS)[number];

export interface Tutor {
  id: string;
  name: string;
  gender: string;
  color: string;
  summary: string;
  voice: string;
  relances: Partial<Record<Situation, number>>; // variants per situation
}

export interface TutorList {
  default: string;
  tutors: Tutor[];
}

const ID = /^[a-z]{1,24}$/;

/** The answer of GET /api/voix/tuteurs, kept only when well formed. */
export function readTutors(raw: unknown): TutorList | null {
  if (!raw || typeof raw !== "object") return null;
  const r = raw as { default?: unknown; tutors?: unknown };
  if (!Array.isArray(r.tutors)) return null;
  const tutors: Tutor[] = [];
  for (const t of r.tutors as Record<string, unknown>[]) {
    if (!t || typeof t.id !== "string" || !ID.test(t.id) || typeof t.name !== "string") continue;
    const relances: Partial<Record<Situation, number>> = {};
    const got = (t.relances ?? {}) as Record<string, unknown>;
    for (const s of SITUATIONS) if (typeof got[s] === "number" && got[s] > 0) relances[s] = got[s] as number;
    tutors.push({
      id: t.id, name: t.name, gender: String(t.gender ?? ""), color: String(t.color ?? "#3B5B8C"),
      summary: String(t.summary ?? ""), voice: String(t.voice ?? ""), relances,
    });
  }
  if (!tutors.length) return null;
  const def = typeof r.default === "string" && tutors.some((t) => t.id === r.default) ? r.default : tutors[0].id;
  return { default: def, tutors };
}

/** The tutor chosen (setting), the default one when the setting is empty or unknown. */
export function chosenTutor(list: TutorList, setting: string): Tutor {
  return list.tutors.find((t) => t.id === setting) ?? list.tutors.find((t) => t.id === list.default) ?? list.tutors[0];
}

/** A variant at random, never the one said just before (when there are several). */
export function nextVariant(count: number, last: number | undefined, rnd: () => number = Math.random): number {
  if (count <= 1) return 0;
  const choices = Array.from({ length: count }, (_, i) => i).filter((i) => i !== last);
  return choices[Math.min(choices.length - 1, Math.floor(rnd() * choices.length))];
}

/** SN1: how many of the last reactions said a new one must differ from. */
export const RECENT = 5;

/** SN1: a variant of `group` never said among the `RECENT` last reactions (`history`: the keys
 * said, oldest first), at random; when every variant was (a small group asked again and
 * again), the one said the longest ago: never the same twice in a row. */
export function freshVariant(group: string, count: number, history: readonly string[], rnd: () => number = Math.random): number {
  if (count <= 1) return 0;
  const recent = history.slice(-RECENT);
  const all = Array.from({ length: count }, (_, i) => i);
  const fresh = all.filter((i) => !recent.includes(`${group}.${i}`));
  if (fresh.length) return fresh[Math.min(fresh.length - 1, Math.floor(rnd() * fresh.length))];
  return all.reduce((best, i) => (recent.lastIndexOf(`${group}.${i}`) < recent.lastIndexOf(`${group}.${best}`) ? i : best), 0);
}

/** The reactions said so far (tutor or Gribou), oldest first: one memory per picker. */
export class SaidKeys {
  readonly keys: string[] = [];
  pick(group: string, count: number, rnd: () => number): string | null {
    if (!count) return null;
    const key = `${group}.${freshVariant(group, count, this.keys, rnd)}`;
    this.keys.push(key);
    if (this.keys.length > 4 * RECENT) this.keys.splice(0, this.keys.length - 4 * RECENT);
    return key;
  }
}

/** Picks the phrase key of a situation (`<situation>.<i>`). SN1: never the variant said just
 * before, nor one of the 5 last reactions said (while the situation has enough variants). */
export class RelancePicker {
  private said = new SaidKeys();
  constructor(private rnd: () => number = Math.random) {}
  key(tutor: Tutor, situation: Situation): string | null {
    return this.said.pick(situation, tutor.relances?.[situation] ?? 0, this.rnd);
  }
}

export function phraseUrl(tutorId: string, key: string): string {
  return `/api/voix/tuteurs/${encodeURIComponent(tutorId)}/dire/${encodeURIComponent(key)}`;
}

/** What the student did → the relance said (null: nothing). Moments of the player. */
export function situationOf(kind: "qcm" | "ne_sais_pas" | "indice" | "solution" | "reprise", correct?: boolean | null): Situation | null {
  if (kind === "qcm") return correct === true ? "bonne" : correct === false ? "erreur" : null;
  if (kind === "reprise") return "reprendre";
  return kind;
}

// --- the spoken start ---------------------------------------------------------------------

export interface Clip {
  url: string;
  text: string; // shown under the statement while it is said
}

/** The clips of a part of the start (`_debut`, `_plan`) from GET …/voix/{part}: one per text
 * said; a text whose synthesis failed is left out (nothing is said, never a stop). */
export function clipsOf(raw: unknown): Clip[] {
  const r = raw as { type?: unknown; beats?: unknown; texts?: unknown } | null;
  if (!r || r.type !== "voice" || !Array.isArray(r.beats)) return [];
  const texts = Array.isArray(r.texts) ? r.texts.map(String) : [];
  const out: Clip[] = [];
  r.beats.forEach((b, i) => {
    const url = (b as { url?: unknown } | null)?.url;
    if (typeof url === "string" && url.startsWith("/api/voix/lecon/")) out.push({ url, text: texts[i] ?? "" });
  });
  return out;
}

/** The start is over when its parts were said (or skipped): step 1 may then start. The plan
 * is waited for only once the header came (else the start ends after the statement). */
export function startOver(s: { debut: boolean; plan: boolean; header: boolean }): boolean {
  return s.debut && (s.plan || !s.header);
}

/** Plays one phrase; resolves when it ends, fails or is refused (no gesture yet). */
export function playPhrase(audio: HTMLAudioElement, url: string, onStart?: () => void, opts: { card?: boolean } = {}): Promise<boolean> {
  return new Promise((resolve) => {
    let release = () => {};
    let over = false;
    const done = (ok: boolean) => {
      if (over) return;
      over = true;
      release();
      audio.onended = audio.onerror = audio.onplaying = audio.onpause = null;
      resolve(ok);
    };
    // S13r: one voice at a time: this phrase stops any other, and is stopped by the next
    const holder = {
      stop: () => {
        audio.pause();
        done(false);
      },
      live: playing(audio, performance.now()), // R32: a phrase gone unseen never holds the floor
    };
    // R15: the preview of the card of the tutors speaks while the lesson is held behind it
    release = floor.claim(opts.card ? floor.markCard(holder) : holder);
    audio.onplaying = onStart ? () => onStart() : null; // S13i: the delays measured
    audio.onended = () => done(true);
    audio.onerror = () => done(false);
    // S13zf: paused from outside (the page left, the student speaks): the phrase is over and the
    // floor is given back, else the lesson's voice waits for it for ever (no voice until the
    // page is loaded again). A late `pause` event of the phrase before is not ours: still playing.
    audio.onpause = () => {
      if (audio.paused) done(audio.ended);
    };
    audio.src = url;
    audio.play().catch(() => done(false));
  });
}
