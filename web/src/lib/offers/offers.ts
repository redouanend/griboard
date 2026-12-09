// S14d: the offers of the beta and the time left, in ONE place (DECISIONS, « Grille de la
// bêta, en minutes », 08/12). Time is always shown in minutes. Nothing is paid nor counted
// yet (accounts, quotas and Stripe come with B0): the plan of the student and the time left
// are SIMULATED, chosen by a developer setting (`?offre=abonne` / `?offre=gratuit`, kept in
// the browser).

export interface Offer {
  id: "pass" | "mensuel" | "trimestriel" | "annuel";
  name: string;
  /** Price shown on the card, in cents. */
  cents: number;
  /** Shown per month (false: a single payment). */
  monthly: boolean;
  minutes: number;
  /** The small line under the price. */
  detail: string;
  /** The offer put forward. */
  featured?: boolean;
}

export const MONTH_MINUTES = 420;

export const OFFERS: readonly Offer[] = [
  { id: "pass", name: "Pass révision", cents: 999, monthly: false, minutes: 360, detail: "7 jours · 360 minutes" },
  { id: "mensuel", name: "Mensuel", cents: 1499, monthly: true, minutes: MONTH_MINUTES, detail: "420 min par mois · sans engagement", featured: true },
  { id: "trimestriel", name: "Trimestriel", cents: 1299, monthly: true, minutes: MONTH_MINUTES, detail: "420 min par mois · 38,97 € tous les 3 mois" },
  { id: "annuel", name: "Annuel", cents: 999, monthly: true, minutes: MONTH_MINUTES, detail: "420 min par mois · 119,88 € par an" },
];

/** Behind « Je suis étudiant » (on declaration). */
export const STUDENT_OFFER = { name: "Étudiant", cents: 999, minutes: 240, detail: "240 min par mois · sur simple déclaration" } as const;

/** The comparison with a private teacher, per hour (rounded: 14,99 € for 420 min ≈ 2,14 €/h). */
export const COMPARISON = { teacher: 30, major: 2 } as const;
export const ASSETS: readonly string[] = ["24 h/24, même la veille d'un contrôle", "sur tes propres documents"];

/** 1499 -> « 14,99 € ». */
export function euros(cents: number): string {
  return `${(cents / 100).toFixed(2).replace(".", ",")} €`;
}

/** The price of an hour of an offer, in euros (a check of the comparison line). */
export function hourPrice(offer: Pick<Offer, "cents" | "minutes">): number {
  return offer.cents / 100 / (offer.minutes / 60);
}

export function studentLine(): string {
  return `${euros(STUDENT_OFFER.cents)}/mois · ${STUDENT_OFFER.minutes} min`;
}

// --- the simulated plan (developer setting) ------------------------------------------------

export type Plan = "gratuit" | "abonne";
export const PLAN_KEY = "griboard-offre-simulee";
export const PLAN_PARAM = "offre";

/** SIMULATED values (no account, no quota before B0). */
export const SIMULATED = { gratuit: { minutes: 18 }, abonne: { minutes: 312 } } as const;

const isPlan = (v: unknown): v is Plan => v === "gratuit" || v === "abonne";

type Store = Pick<Storage, "getItem" | "setItem">;

/** The plan: `?offre=` of the address (then kept in the browser), else the one kept, else free. */
export function readPlan(search: string, store: Store | null | undefined): Plan {
  try {
    const asked = new URLSearchParams(search).get(PLAN_PARAM);
    if (isPlan(asked)) {
      store?.setItem(PLAN_KEY, asked);
      return asked;
    }
    const kept = store?.getItem(PLAN_KEY);
    return isPlan(kept) ? kept : "gratuit";
  } catch {
    return "gratuit"; // storage refused (private mode)
  }
}

/** B0b: the simulated plan was asked (`?offre=` or kept): it wins over the real balance. */
export function simulatedAsked(search: string, store: Store | null | undefined): boolean {
  try {
    return isPlan(new URLSearchParams(search).get(PLAN_PARAM)) || isPlan(store?.getItem(PLAN_KEY));
  } catch {
    return false;
  }
}

export interface TimeLeft {
  plan: Plan;
  minutes: number;
  /** The text of the pill. */
  label: string;
  /** « Passer à Major » next to it (free students only). */
  upgrade: boolean;
  /** B0b: « il te reste environ 2 leçons » (the real balance only). */
  lessons?: string;
}

export function timeLeft(plan: Plan): TimeLeft {
  const minutes = SIMULATED[plan].minutes;
  return plan === "abonne"
    ? { plan, minutes, label: `${minutes} min restantes`, upgrade: false }
    : { plan, minutes, label: `${minutes} min cette semaine`, upgrade: true };
}
