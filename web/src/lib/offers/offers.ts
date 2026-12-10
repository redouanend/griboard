// S14d: the offers of the beta and the time left. Time is always shown in minutes.
// B0h: the grid (prices, minutes) is written in ONE place, the API (api/app/grille.py, setting
// GRILLE), served by `GET /offres`; `grille.json` is its default copy (written by
// `python -m app.grille --write`, checked by the API tests), shown until the API answers.
// The developer setting `?offre=abonne` / `?offre=gratuit` still SIMULATES the time pill.
import { apiPath } from "@/lib/api";

import DEFAULT_JSON from "./grille.json";

export type OfferId = "pass" | "mensuel" | "trimestriel" | "annuel" | "etudiant";

/** One offer of the grid, as the API serves it. */
export interface GridOffer {
  id: OfferId;
  nom: string;
  /** Per month for a subscription, the whole price for the pass (cents). */
  cents: number;
  /** One payment (every `mois` months; the pass: `cents`). */
  facture_cents: number;
  /** Months per payment (0: the pass). */
  mois: number;
  minutes: number;
  jours: number;
  en_avant: boolean;
}

export interface Grid {
  offres: GridOffer[];
  gratuit: { offertes: number; semaine: number };
  minutes_par_lecon: number;
}

export interface Offer {
  id: Exclude<OfferId, "etudiant">;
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

export const DEFAULT_GRID: Grid = { ...(DEFAULT_JSON as { offres: GridOffer[] }), gratuit: { offertes: 30, semaine: 15 }, minutes_par_lecon: 8 };

/** 1499 -> « 14,99 € ». */
export function euros(cents: number): string {
  return `${(cents / 100).toFixed(2).replace(".", ",")} €`;
}

function every(o: GridOffer): string {
  if (o.mois === 3) return ` · ${euros(o.facture_cents)} tous les 3 mois`;
  if (o.mois === 12) return ` · ${euros(o.facture_cents)} par an`;
  if (o.mois > 1) return ` · ${euros(o.facture_cents)} tous les ${o.mois} mois`;
  return "";
}

/** The small line of a card: minutes always, never hours. */
export function detailOf(o: GridOffer): string {
  if (o.mois === 0) return `${o.jours} jours · ${o.minutes} minutes`;
  if (o.id === "etudiant") return `${o.minutes} min par mois · sur simple déclaration`;
  return `${o.minutes} min par mois${o.mois === 1 ? " · sans engagement" : every(o)}`;
}

/** The cards of « Passer à Major » (the student offer apart). */
export function offersOf(grid: Grid): Offer[] {
  return grid.offres
    .filter((o) => o.id !== "etudiant")
    .map((o) => ({
      id: o.id as Offer["id"],
      name: o.nom,
      cents: o.cents,
      monthly: o.mois > 0,
      minutes: o.minutes,
      detail: detailOf(o),
      ...(o.en_avant ? { featured: true } : {}),
    }));
}

/** Behind « Je suis étudiant » (on declaration). */
export function studentOfferOf(grid: Grid): { name: string; cents: number; minutes: number; detail: string } {
  const o = grid.offres.find((x) => x.id === "etudiant")!;
  return { name: o.nom, cents: o.cents, minutes: o.minutes, detail: detailOf(o) };
}

/** The minutes of a month of the subscription put forward. */
export function monthMinutesOf(grid: Grid): number {
  return (grid.offres.find((o) => o.en_avant) ?? grid.offres.find((o) => o.mois > 0))?.minutes ?? 0;
}

/** The default copy (before the API answers, and the tests). */
export const OFFERS: readonly Offer[] = offersOf(DEFAULT_GRID);
export const STUDENT_OFFER = studentOfferOf(DEFAULT_GRID);
export const MONTH_MINUTES = monthMinutesOf(DEFAULT_GRID);

/** The price of an hour of an offer, in euros (the comparison line). */
export function hourPrice(offer: Pick<Offer, "cents" | "minutes">): number {
  return offer.cents / 100 / (offer.minutes / 60);
}

/** The comparison with a private teacher, per hour: Major from the card put forward. */
export function comparisonOf(grid: Grid): { teacher: number; major: string } {
  const featured = offersOf(grid).find((o) => o.featured) ?? offersOf(grid)[0];
  return { teacher: 30, major: (Math.round(hourPrice(featured) * 10) / 10).toFixed(1).replace(".", ",").replace(",0", "") };
}
export const COMPARISON = comparisonOf(DEFAULT_GRID);
export const ASSETS: readonly string[] = ["24 h/24, même la veille d'un contrôle", "sur tes propres documents"];

export function studentLine(grid: Grid = DEFAULT_GRID): string {
  const s = studentOfferOf(grid);
  return `${euros(s.cents)}/mois · ${s.minutes} min`;
}

const isOffer = (v: unknown): v is GridOffer => {
  const o = v as GridOffer;
  return !!o && typeof o.id === "string" && typeof o.nom === "string" && Number.isFinite(o.cents) && Number.isFinite(o.minutes) && Number.isFinite(o.mois) && Number.isFinite(o.facture_cents);
};

/** The answer of `GET /offres`, else the default copy (an offer missing or malformed). */
export function readGrid(raw: unknown): Grid {
  const r = raw as Partial<Grid> | null;
  const offres = Array.isArray(r?.offres) ? r.offres.filter(isOffer) : [];
  const ids = new Set(offres.map((o) => o.id));
  if (!DEFAULT_GRID.offres.every((o) => ids.has(o.id))) return DEFAULT_GRID;
  const free = r?.gratuit;
  return {
    offres: offres.map((o) => ({ ...o, jours: Number(o.jours) || 0, en_avant: !!o.en_avant })),
    gratuit: free && Number.isFinite(free.offertes) && Number.isFinite(free.semaine) ? { offertes: free.offertes, semaine: free.semaine } : DEFAULT_GRID.gratuit,
    minutes_par_lecon: Number.isFinite(r?.minutes_par_lecon) ? Number(r?.minutes_par_lecon) : DEFAULT_GRID.minutes_par_lecon,
  };
}

let asked: Promise<Grid> | null = null;

/** The grid of the API, asked once per page (the default copy when it does not answer). */
export function fetchGrid(fetcher: typeof fetch = fetch): Promise<Grid> {
  if (!asked || fetcher !== fetch) {
    const p = fetcher(apiPath("offres"), { cache: "no-store" })
      .then(async (res) => (res.ok ? readGrid(await res.json()) : DEFAULT_GRID))
      .catch(() => DEFAULT_GRID);
    if (fetcher !== fetch) return p;
    asked = p;
  }
  return asked;
}

// --- the simulated plan (developer setting) ------------------------------------------------

export type Plan = "gratuit" | "abonne";
export const PLAN_KEY = "griboard-offre-simulee";
export const PLAN_PARAM = "offre";

/** SIMULATED values (no account, no quota before B0). */
export const SIMULATED = { gratuit: { minutes: 12 }, abonne: { minutes: 312 } } as const;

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
