// P1: what the cards of « Mon compte » say (the mock-up of 15/12): the minutes, the offer, the
// greeting. Pure functions: the page (components/compte/AccountOverview.tsx) only lays them out.
import type { Grid } from "@/lib/offers/offers";
import type { Balance } from "@/lib/temps/temps";

import type { Me, PaymentState } from "./account";

const day = (d: Date): string => d.toLocaleDateString("fr-FR", { day: "2-digit", month: "2-digit", timeZone: "Europe/Paris" });
const date = (iso: string): string => new Date(iso).toLocaleDateString("fr-FR", { timeZone: "Europe/Paris" });

/** The next Monday. B0b (api/app/accounts/temps.py, week_key): the free week starts on Monday
 * 0 h, Europe/Paris; the balance is then TEMPS_SEMAINE_MIN again, what was left is not carried
 * over (week_used starts again at 0). Never today. */
export function nextMonday(now: Date): Date {
  const paris = new Date(now.toLocaleString("en-US", { timeZone: "Europe/Paris" }));
  const wait = ((8 - paris.getDay()) % 7) || 7;
  return new Date(now.getTime() + wait * 86_400_000);
}

export interface MinutesCard {
  admin: boolean;
  /** « 18 min » (or « ∞ » for an admin). */
  big: string;
  small: string;
  /** 0..1, the bar (null: no bar). */
  ratio: number | null;
  rule: string;
  /** « Avoir plus de minutes ». */
  more: boolean;
}

export function minutesCard(b: Balance | null, grid: Grid, payment: PaymentState | undefined, admin: boolean, now: Date = new Date()): MinutesCard {
  if (admin) return { admin: true, big: "∞", small: "admin", ratio: null, rule: "Pas de limite de minutes pour un compte administrateur.", more: false };
  const m = Math.floor(b?.minutes ?? 0);
  const of = (total: number) => (total > 0 ? Math.max(0, Math.min(1, (b?.minutes ?? 0) / total)) : null);
  const week = grid.gratuit.semaine;
  if (b?.abonne) {
    const plan = grid.offres.find((o) => o.id === b.offre);
    const total = plan?.minutes ?? 0;
    const end = payment?.fin ? date(payment.fin) : "";
    // B0b: a subscriber's minutes are counted per month from the day of the subscription; what is
    // left is not carried over (period_used starts again at 0)
    const n = Math.round(total);
    const rule = b.periode === "pass"
      ? `Pass révision${n ? ` : ${n} min` : ""}${end ? ` jusqu'au ${end}` : ""}`
      : n
        ? `${n} min de tableau par mois, remises à ${n} chaque mois à la date de ton abonnement (non cumulables)`
        : "Tes minutes sont remises à zéro chaque mois à la date de ton abonnement (non cumulables)";
    return { admin: false, big: `${m} min`, small: "restantes", ratio: of(total), rule, more: true };
  }
  if (b?.periode === "offertes") {
    return { admin: false, big: `${m} min`, small: "offertes", ratio: of(grid.gratuit.offertes), rule: `Tes ${grid.gratuit.offertes} min de tableau offertes, puis ${week} min de tableau par semaine, remises à ${week} chaque lundi (non cumulables)`, more: true };
  }
  return { admin: false, big: `${m} min`, small: "restantes", ratio: of(week), rule: `${week} min de tableau par semaine, remises à ${week} le lundi ${day(nextMonday(now))} (non cumulables)`, more: true };
}

export interface OfferCard {
  /** « Gratuite », « Plus mensuel », « Pass révision ». */
  badge: string;
  free: boolean;
  line: string;
  /** « Gérer mon abonnement » (the Stripe portal). */
  manage: boolean;
}

export function offerCard(payment: PaymentState | undefined, grid: Grid, names: Record<string, string>): OfferCard {
  if (!payment?.offre) {
    return { badge: "Gratuite", free: true, line: `${grid.gratuit.offertes} min de tableau offertes à l'inscription, puis ${grid.gratuit.semaine} min de tableau par semaine, non cumulables.`, manage: !!payment?.gerer };
  }
  const end = payment.fin ? date(payment.fin) : "";
  // the words of B0h kept (« payée jusqu'au », « résiliée, prend fin le »)
  const line = !end
    ? "Ton offre est active."
    : payment.resiliation
      ? `Offre résiliée, prend fin le ${end}.`
      : payment.abonnement
        ? `Offre payée jusqu'au ${end}, renouvelée ce jour-là.`
        : `Offre payée jusqu'au ${end}.`;
  return { badge: names[payment.offre] ?? payment.offre, free: false, line, manage: payment.gerer };
}

/** « Salut Léa ! » (the first name, else the start of the e-mail, else nothing). */
export function greeting(me: Me): string {
  const name = me.eleve?.nom?.trim();
  return name ? `Salut ${name} !` : "Salut !";
}

/** The letter of the avatar. */
export function initialOf(me: Me): string {
  const source = me.eleve?.nom?.trim() || me.eleve?.email || "?";
  return source.charAt(0).toLocaleUpperCase("fr-FR");
}
