// S14d: the offers of the beta and the time left. Time is always shown in minutes.
// B0h: the grid (prices, minutes) is written in ONE place, the API (api/app/grille.py, setting
// GRILLE), served by `GET /offres`; `grille.json` is its default copy (written by
// `python -m app.grille --write`, checked by the API tests), shown until the API answers.
// T1: three offers (Essentiel, Plus, Intensif) in three periods, the Pass révision apart; the
// Étudiant offer is gone.
// The developer setting `?offre=abonne` / `?offre=gratuit` still SIMULATES the time pill.
import { apiPath } from "@/lib/api";

import DEFAULT_JSON from "./grille.json";

/** T1 (DECISIONS 10/12 3 h 30): three offers, each billed per month, quarter or year. */
export type Periode = "mensuel" | "trimestriel" | "annuel";
export type OffreKey = "essentiel" | "plus" | "intensif";
/** The id of a plan: `<offre>_<periode>` (Stripe lookup key `griboard_<offre>_<periode>`), or the pass. */
export type OfferId = `${OffreKey}_${Periode}` | "pass";

export const PERIODES: readonly { id: Periode; label: string }[] = [
  { id: "mensuel", label: "Mensuel" },
  { id: "trimestriel", label: "Trimestriel" },
  { id: "annuel", label: "Annuel" },
];
export const OFFRES: readonly OffreKey[] = ["essentiel", "plus", "intensif"];
/** The line of each card (Redouane's mock-up). */
export const PHRASES: Record<OffreKey, string> = {
  essentiel: "Pour apprendre de temps en temps",
  plus: "Pour progresser chaque semaine",
  intensif: "Pour travailler tous les jours",
};
/** The three ticks of every card (« Tous les modes »: no « packs » before Emilie's written agreement). */
export const INCLUDED: readonly string[] = ["Tous les modes", "Tous les tuteurs", "Tous les sujets"];

/** One offer of the grid, as the API serves it. */
export interface GridOffer {
  id: OfferId;
  nom: string;
  /** "essentiel", "plus", "intensif" or "pass". */
  offre: OffreKey | "pass";
  /** "" for the pass. */
  periode: Periode | "";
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

/** A card of the offers window, for the period chosen. */
export interface Card {
  id: OfferId;
  offre: OffreKey;
  name: string;
  /** Per month, in cents. */
  cents: number;
  /** Minutes per month. */
  minutes: number;
  phrase: string;
  /** How it is billed (« Facturé 17,97 € tous les 3 mois »). */
  billing: string;
  /** Plus: framed. */
  featured: boolean;
}

export const DEFAULT_GRID: Grid = { ...(DEFAULT_JSON as { offres: GridOffer[] }), gratuit: { offertes: 30, semaine: 10 }, minutes_par_lecon: 8 };

/** 1499 -> « 14,99 € ». */
export function euros(cents: number): string {
  return `${(cents / 100).toFixed(2).replace(".", ",")} €`;
}

/** How an offer is billed: minutes never in hours. */
export function billingOf(o: GridOffer): string {
  if (o.mois === 0) return `Payé une fois · valable ${o.jours} jours`;
  if (o.mois === 1) return "Facturé chaque mois · sans engagement";
  if (o.mois === 12) return `Facturé ${euros(o.facture_cents)} par an`;
  return `Facturé ${euros(o.facture_cents)} tous les ${o.mois} mois`;
}

/** The line of an offer in the CGV: minutes always, never hours. */
export function detailOf(o: GridOffer): string {
  if (o.mois === 0) return `${o.jours} jours · ${o.minutes} minutes`;
  return `${o.minutes} min de tableau par mois · ${billingOf(o).replace("Facturé", "facturé")}`;
}

const find = (grid: Grid, id: string) => grid.offres.find((o) => o.id === id);

/** The three cards of a period, in the order Essentiel, Plus, Intensif. */
export function cardsOf(grid: Grid, periode: Periode): Card[] {
  return OFFRES.map((offre) => find(grid, `${offre}_${periode}`))
    .filter((o): o is GridOffer => !!o)
    .map((o) => ({
      id: o.id,
      offre: o.offre as OffreKey,
      name: o.nom,
      cents: o.cents,
      minutes: o.minutes,
      phrase: PHRASES[o.offre as OffreKey],
      billing: billingOf(o),
      featured: o.en_avant,
    }));
}

// --- P2: the page /offres in columns ------------------------------------------------------------

/** P2: the period selected first on /offres. */
export const DEFAULT_PERIODE: Periode = "annuel";

/** P2: the largest saving of a period over the monthly price, in whole percent (0: none), read in
 * the grid, never written by hand. */
export function discountOf(grid: Grid, periode: Periode): number {
  let best = 0;
  for (const offre of OFFRES) {
    const month = find(grid, `${offre}_mensuel`);
    const other = find(grid, `${offre}_${periode}`);
    if (!month || !other || month.cents <= 0) continue;
    best = Math.max(best, Math.round((1 - other.cents / month.cents) * 100));
  }
  return best;
}

/** P2: « environ 15 leçons » (MINUTES_PAR_LECON of the API). */
export function lessonsOf(minutes: number, perLesson: number): number {
  return perLesson > 0 ? Math.round(minutes / perLesson) : 0;
}

/** P2: the line under the price: « 59,88 € facturés une fois par an ». */
export function billedLine(o: Pick<GridOffer, "mois" | "facture_cents" | "jours">): string {
  if (o.mois === 0) return `Payé une fois · valable ${o.jours} jours`;
  if (o.mois === 1) return "Facturé chaque mois · sans engagement";
  if (o.mois === 12) return `${euros(o.facture_cents)} facturés une fois par an`;
  return `${euros(o.facture_cents)} facturés tous les ${o.mois} mois`;
}

/** P2: a column of /offres. */
export interface Column extends Card {
  billed: string;
  lessons: number;
}

/** P2: the three columns of a period (Essentiel, Plus, Intensif). */
export function columnsOf(grid: Grid, periode: Periode): Column[] {
  return cardsOf(grid, periode).map((c) => {
    const o = find(grid, c.id)!;
    return { ...c, billed: billedLine(o), lessons: lessonsOf(c.minutes, grid.minutes_par_lecon) };
  });
}

/** P2: the free rule, under the columns (read in the grid: `gratuit` of the API). */
export function freeRuleOf(grid: Grid): string {
  return `Sans offre : ${grid.gratuit.offertes} min de tableau offertes à l'inscription, puis ${grid.gratuit.semaine} min de tableau par semaine (non cumulables).`;
}

/** The Pass révision, shown apart under the cards. */
export function passOf(grid: Grid): { id: "pass"; name: string; cents: number; minutes: number; jours: number } {
  const o = find(grid, "pass")!;
  return { id: "pass", name: o.nom, cents: o.cents, minutes: o.minutes, jours: o.jours };
}

/** The subscriptions of the grid, Essentiel to Intensif, monthly first. */
export function subscriptionsOf(grid: Grid): GridOffer[] {
  return grid.offres.filter((o) => o.mois > 0);
}

/** The monthly offer put forward (Plus). */
export function featuredOf(grid: Grid): GridOffer {
  const subs = subscriptionsOf(grid);
  return subs.find((o) => o.en_avant && o.mois === 1) ?? subs[0];
}

/** The minutes of a month of the offer put forward. */
export function monthMinutesOf(grid: Grid): number {
  return featuredOf(grid)?.minutes ?? 0;
}

/** The smallest and largest minutes per month of the offers. */
export function minutesRangeOf(grid: Grid): [number, number] {
  const all = subscriptionsOf(grid).map((o) => o.minutes);
  return [Math.min(...all), Math.max(...all)];
}

/** The default copy (before the API answers, and the tests). */
export const MONTH_MINUTES = monthMinutesOf(DEFAULT_GRID);

/** The price of an hour of an offer, in euros (the comparison line). */
export function hourPrice(offer: Pick<GridOffer, "cents" | "minutes">): number {
  return offer.cents / 100 / (offer.minutes / 60);
}

/** The comparison with a private teacher, per hour: Major from the monthly offer put forward. */
export function comparisonOf(grid: Grid): { teacher: number; major: string } {
  return { teacher: 30, major: (Math.round(hourPrice(featuredOf(grid)) * 10) / 10).toFixed(1).replace(".", ",").replace(",0", "") };
}
export const COMPARISON = comparisonOf(DEFAULT_GRID);
export const ASSETS: readonly string[] = ["24 h/24, même la veille d'un contrôle", "sur tes propres documents"];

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
    offres: offres.map((o) => {
      const known = DEFAULT_GRID.offres.find((d) => d.id === o.id);
      return { ...o, offre: o.offre ?? known?.offre ?? "pass", periode: o.periode ?? known?.periode ?? "", jours: Number(o.jours) || 0, en_avant: !!o.en_avant };
    }),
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
  /** « Voir les offres » next to it (free students only). */
  upgrade: boolean;
  /** B0b: « environ 2 tableaux » (the real balance only). */
  lessons?: string;
  /** A1: an account of ADMIN_EMAILS (« ∞ admin », minutes not limited). */
  admin?: boolean;
}

export function timeLeft(plan: Plan): TimeLeft {
  const minutes = SIMULATED[plan].minutes;
  return plan === "abonne"
    ? { plan, minutes, label: `${minutes} min de tableau`, upgrade: false }
    : { plan, minutes, label: `${minutes} min de tableau cette semaine`, upgrade: true };
}
