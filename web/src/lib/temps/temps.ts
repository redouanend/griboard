// B0b: the minutes of lesson, counted by the API. The browser only sends pieces of time
// (`{ms, vitesse, etat}`: « actif », « pause » or « cache ») every REPORT_MS and when the lesson
// leaves; the API brings them back to the speed 1x and bounds them (never more than the real
// time elapsed × the highest speed). The balance (GET /temps) feeds the time pill and the card
// « Passer à Major ». Without a database (`comptes: false`) nothing is counted here.
import { apiPath } from "@/lib/api";
import { writeInit } from "@/lib/compte/account";
import { fetchAgain } from "@/lib/lesson/retry";

// B0g (DECISIONS 10/12 01 h 05): « attente » = the step played, the lesson waits (an answer, the
// next step in step-by-step mode): the API counts 2 minutes of it in a row at most, until a
// piece marked `action` (a click, a word, a key, the tab shown again) or « actif »
/** B0g: the event of a word of the student (spoken or typed), an action for the time counted. */
export const STUDENT_ACTION = "griboard-action";

export type PieceState = "actif" | "attente" | "pause" | "cache";

export interface Piece {
  ms: number;
  vitesse: number;
  etat: PieceState;
  action?: true;
}

export interface Bonus {
  minutes: number;
  instagram: string;
  tiktok: string;
}

export interface Balance {
  comptes: boolean;
  connecte: boolean;
  offre: string; // "sans_compte", "gratuit" or the plan
  abonne: boolean;
  minutes: number; // left
  lecons: number; // « environ N tableaux » (P2: was « il te reste environ N leçons »)
  periode: string; // "sans_compte", "offertes", "semaine", "mois", "pass"
  bonus: Bonus | null;
  repos: boolean; // Gribou rests (the daily cap): everyone, subscribers too (B0f)
  /** A1: an account of ADMIN_EMAILS: never stopped by its minutes (« ∞ admin », no « Voir les offres »). */
  admin?: boolean;
  /** B0e: without an account, the minutes a new account gets (no lesson without one). */
  offertes?: number;
  /** P2: the free minutes of a week (the rule shown in the window of the pill). */
  semaine?: number;
  /** P2: the minutes of a period (the plan's per month or pass, else the week's). */
  minutesPeriode?: number;
  /** P2: the day (YYYY-MM-DD, Paris) the minutes come back; the end or renewal of the plan. */
  recharge?: string;
  fin?: string;
}

export const NO_ACCOUNTS: Balance = { comptes: false, connecte: false, offre: "", abonne: false, minutes: 0, lecons: 0, periode: "", bonus: null, repos: false };

export const REPORT_MS = 30_000;
export const TICK_MS = 1000;
export const RESTING = "Gribou se repose, reviens demain.";
export const EMPTY = "Tu as utilisé tes minutes de tableau : choisis une offre pour continuer.";
export const TOO_MANY = "Doucement : trop de demandes en peu de temps. Réessaie dans un moment.";
// B0f: the database of the accounts out of reach (api/app/routes/temps.py DATABASE_DOWN)
export const DATABASE_DOWN = "Gribou n'arrive pas à ouvrir ta fiche : réessaie dans un instant.";

const num = (v: unknown): number => (typeof v === "number" && Number.isFinite(v) ? v : 0);
const str = (v: unknown): string => (typeof v === "string" ? v : "");

export function readBalance(raw: unknown): Balance {
  if (!raw || typeof raw !== "object") return NO_ACCOUNTS;
  const o = raw as Record<string, unknown>;
  if (o.comptes !== true) return NO_ACCOUNTS;
  const b = o.bonus && typeof o.bonus === "object" ? (o.bonus as Record<string, unknown>) : null;
  return {
    comptes: true,
    connecte: o.connecte === true,
    offre: str(o.offre),
    abonne: o.abonne === true,
    minutes: Math.max(0, num(o.minutes)),
    lecons: Math.max(0, Math.round(num(o.lecons))),
    periode: str(o.periode),
    bonus: b ? { minutes: num(b.minutes), instagram: str(b.instagram), tiktok: str(b.tiktok) } : null,
    repos: o.repos === true,
    ...(o.admin === true ? { admin: true } : {}),
    ...(o.connecte !== true && num(o.offertes) > 0 ? { offertes: num(o.offertes) } : {}),
    ...(num(o.semaine) > 0 ? { semaine: num(o.semaine) } : {}),
    ...(num(o.minutes_periode) > 0 ? { minutesPeriode: num(o.minutes_periode) } : {}),
    ...(str(o.recharge) ? { recharge: str(o.recharge) } : {}),
    ...(str(o.fin) ? { fin: str(o.fin) } : {}),
  };
}

/** « environ 2 tableaux » (P2, Redouane 16/12: minutes « de tableau », lessons said « tableaux »). */
export function lessonsLine(b: Pick<Balance, "minutes" | "lecons" | "admin">): string {
  if (b.admin) return "minutes illimitées (compte admin)"; // A1
  if (b.minutes <= 0) return "plus de minutes de tableau";
  if (b.lecons <= 1) return b.minutes >= 1 ? "environ 1 tableau" : "moins d'un tableau";
  return `environ ${b.lecons} tableaux`;
}

/** The text of the pill: the minutes left, said for the period. */
export function pillLabel(b: Balance): string {
  if (b.admin) return "∞ admin"; // A1: never stopped by its minutes
  const m = Math.floor(b.minutes);
  if (b.abonne) return `${m} min de tableau`;
  if (b.periode === "semaine") return `${m} min de tableau cette semaine`;
  if (b.periode === "offertes") return `${m} min de tableau offertes`;
  if (!b.connecte && b.offertes) return `${Math.floor(b.offertes)} min de tableau offertes`; // B0e
  return `${m} min sans compte`;
}

// --- the shared balance (the pill, the card, the lesson) ---------------------------------------

let current: Balance | null = null;
let pending: Promise<Balance> | null = null;
const listeners = new Set<(b: Balance) => void>();

export function setBalance(b: Balance): void {
  current = b;
  for (const l of listeners) l(b);
}

export function onBalance(listener: (b: Balance) => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

/** GET /temps; never throws (out of reach: no accounts). */
export async function fetchBalance(fetcher: typeof fetch = fetch): Promise<Balance> {
  try {
    const res = await fetcher(apiPath("temps"), { credentials: "same-origin", cache: "no-store" });
    if (!res.ok) return NO_ACCOUNTS;
    const b = readBalance(await res.json());
    setBalance(b);
    return b;
  } catch {
    return NO_ACCOUNTS;
  }
}

export function currentBalance(): Promise<Balance> {
  if (current) return Promise.resolve(current);
  pending ??= fetchBalance().finally(() => {
    pending = null;
  });
  return pending;
}

// --- the clock of a lesson -----------------------------------------------------------------------

/** Pieces of time, merged while the state and the speed stay the same. */
export class LessonClock {
  private pieces: Piece[] = [];
  private last: number | null = null;
  private acted = false;
  private halted = false;

  /** FIA1: the lesson stopped by an error of ours (tick it first: the time before the error
   * stays to send); no time after it is counted until `resume`. */
  halt(now: number): void {
    this.halted = true;
    this.last = now;
  }

  /** FIA1: the lesson goes on (« Réessayer la suite » worked): counted again from `now`. */
  resume(now: number): void {
    this.halted = false;
    this.last = now;
  }

  get stopped(): boolean {
    return this.halted;
  }

  /** B0g: the student acted (click, word, key, tab shown again): the next piece says so. */
  act(): void {
    this.acted = true;
  }

  /** The time since the last call goes to `state` and `speed` (called every second: a change
   * of state is off by one second at most). */
  tick(now: number, state: PieceState, speed: number): void {
    if (!this.halted && this.last !== null && now > this.last) this.add(now - this.last, state, speed);
    this.last = now;
  }

  private add(ms: number, etat: PieceState, vitesse: number): void {
    const end = this.pieces[this.pieces.length - 1];
    if (end && end.etat === etat && end.vitesse === vitesse && !this.acted) end.ms += ms;
    else this.pieces.push({ ms, vitesse, etat, ...(this.acted ? { action: true as const } : {}) });
    this.acted = false;
  }

  /** The pieces to send (and forgets them). */
  take(): Piece[] {
    const out = this.pieces.map((p) => ({ ...p, ms: Math.round(p.ms) })).filter((p) => p.ms > 0);
    this.pieces = [];
    return out;
  }
}

/** FIA1: the clock of a lesson stopped by an error of ours (`halted`), or that goes on: at the
 * stop, the time before it is sent once (`send`: ticks and reports), then nothing more. */
export function haltOrResume(clock: LessonClock, halted: boolean, now: number, send: () => void): void {
  if (halted && !clock.stopped) {
    send();
    clock.halt(now);
  } else if (!halted && clock.stopped) {
    clock.resume(now);
  }
}

/** POST /temps/lecon/{id}: the new balance, or null (no accounts, refused, out of reach). */
export async function reportTime(lessonId: string, pieces: Piece[], fetcher: typeof fetch = fetch): Promise<Balance | null> {
  if (!lessonId || !pieces.length) return null;
  try {
    // R14: a 5xx or a network cut tried again twice (the API bounds the minutes by the real time)
    const res = await fetchAgain(() => fetcher(apiPath(`temps/lecon/${encodeURIComponent(lessonId)}`), { ...writeInit("POST", { morceaux: pieces }), keepalive: true }));
    if (!res.ok) return null;
    const b = readBalance(await res.json());
    if (b.comptes) setBalance(b);
    return b;
  } catch {
    return null;
  }
}

/** POST /temps/bonus (« C'est fait »): the new balance and whether it was granted. */
export async function takeBonus(fetcher: typeof fetch = fetch): Promise<{ balance: Balance; granted: boolean } | null> {
  try {
    const res = await fetcher(apiPath("temps/bonus"), writeInit("POST"));
    if (!res.ok) return null;
    const raw = (await res.json()) as Record<string, unknown>;
    const balance = readBalance(raw);
    setBalance(balance);
    return { balance, granted: raw.accorde === true };
  } catch {
    return null;
  }
}

// --- a start refused -------------------------------------------------------------------------------

export type Refusal = "compte" | "solde" | "repos" | "trop" | "base";

/** The refusal of a lesson start, from the error of `followStart` (« garde-solde »…). */
export function refusalOf(message: string): Refusal | null {
  const code = message.startsWith("garde-") ? message.slice(6) : "";
  return code === "compte" || code === "solde" || code === "repos" || code === "trop" || code === "base" ? code : null;
}

// --- B0e: the check made after a start (a slow database) ----------------------------------------

export const LATE_POLL_MS = 700;
export const LATE_POLL_TRIES = 45;

/** Asks the API until the check after the start is done: the refusal (the lesson stops with
 * the usual card), `cgu` (D4: the CGU of this version not accepted: « Les CGU ont changé »,
 * then the lesson starts again), or null (it goes on). Never throws. */
export async function lateCheck(
  lessonId: string,
  fetcher: typeof fetch = fetch,
  sleep: (ms: number) => Promise<void> = (ms) => new Promise((r) => setTimeout(r, ms)),
  tries = LATE_POLL_TRIES,
): Promise<Refusal | "cgu" | null> {
  for (let i = 0; i < tries; i++) {
    try {
      const res = await fetcher(apiPath(`temps/lecon/${encodeURIComponent(lessonId)}/controle`), { cache: "no-store" });
      if (res.ok) {
        const body = (await res.json()) as { pret?: unknown; arret?: { code?: unknown } | null };
        if (body.arret && body.arret.code === "cgu") return "cgu"; // D4
        if (body.arret && typeof body.arret.code === "string") return refusalOf(`garde-${body.arret.code}`);
        if (body.pret === true) return null;
      }
    } catch {
      // the network: asked again
    }
    await sleep(LATE_POLL_MS);
  }
  return null;
}
