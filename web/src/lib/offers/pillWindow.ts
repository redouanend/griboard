// P2: what the small window of the time pill says (the pill is clicked): the balance with its
// lessons, the rule of the minutes (free: N per week, not cumulative, and the day they come
// back; a subscriber: the minutes of the offer and its renewal; an administrator: « ∞ admin »).
// Pure: the pill gives the balance of the API (GET /temps) and the grid.
import type { Balance } from "@/lib/temps/temps";

import { lessonsOf, type Grid, type TimeLeft } from "./offers";

export interface PillWindow {
  /** « 12 min » or « ∞ admin ». */
  balance: string;
  /** « environ 2 tableaux », or "" (admin). */
  lessons: string;
  /** One to three short lines. */
  rules: string[];
}

const DAY = new Intl.DateTimeFormat("fr-FR", { weekday: "long", day: "numeric", month: "long", timeZone: "UTC" });
const DATE = new Intl.DateTimeFormat("fr-FR", { day: "numeric", month: "long", year: "numeric", timeZone: "UTC" });

/** "2026-12-21" -> a Date at 0 h UTC (the day of Paris, written by the API). */
function dayOf(iso: string): Date | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  return m ? new Date(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3]))) : null;
}

/** « lundi 21 décembre ». */
export function dayLabel(iso: string): string {
  const d = dayOf(iso);
  return d ? DAY.format(d) : "";
}

/** « 31 janvier 2027 ». */
export function dateLabel(iso: string): string {
  const d = dayOf(iso);
  return d ? DATE.format(d) : "";
}

/** The next Monday after `today` (YYYY-MM-DD), when the API did not say it (simulated values). */
export function nextMonday(today: Date): string {
  const d = new Date(Date.UTC(today.getFullYear(), today.getMonth(), today.getDate()));
  const ahead = ((8 - d.getUTCDay()) % 7) || 7; // Monday = 1; on a Monday: the next one
  d.setUTCDate(d.getUTCDate() + ahead);
  return d.toISOString().slice(0, 10);
}

function lessonsText(n: number, minutes: number): string {
  if (minutes <= 0) return "plus de minutes de tableau";
  if (n <= 1) return minutes >= 1 ? "environ 1 tableau" : "moins d'un tableau";
  return `environ ${n} tableaux`;
}

const minutesText = (m: number) => `${Math.floor(m)} min`;

export interface PillWindowInput {
  /** The balance of the API, or null (no accounts, or the simulated values). */
  balance: Balance | null;
  /** What the pill shows (the simulated values too). */
  time: TimeLeft;
  grid: Grid;
  today: Date;
}

export function pillWindowOf({ balance: b, time, grid, today }: PillWindowInput): PillWindow {
  // A1: one reading of the admin on the site: Balance.admin (GET /temps), carried by the pill
  if (time.admin) return { balance: time.label, lessons: "", rules: ["Compte administrateur : minutes illimitées."] };
  const perLesson = grid.minutes_par_lecon;
  const weekly = b?.semaine ?? grid.gratuit.semaine;
  const minutes = time.minutes;
  const out = { balance: minutesText(minutes), lessons: lessonsText(lessonsOf(minutes, perLesson), minutes) };
  const back = (iso: string) => `Elles reviennent ${dayLabel(iso)}.`;
  if (b && !b.connecte) {
    // B0e: no lesson without an account
    return { ...out, lessons: "en créant ton compte", rules: [`${grid.gratuit.offertes} min de tableau offertes à l'inscription, puis ${weekly} min de tableau par semaine (non cumulables).`] };
  }
  if (time.plan === "abonne") {
    const plan = b ? grid.offres.find((o) => o.id === b.offre) : undefined;
    const name = plan?.nom ?? "ton offre";
    const per = b?.minutesPeriode ?? plan?.minutes;
    if (b?.periode === "pass") {
      const what = per ? `${name} : ${Math.round(per)} min de tableau` : name;
      return { ...out, rules: [`${what}${b.fin ? ` jusqu'au ${dateLabel(b.fin)}` : ""}.`] };
    }
    const rules = [per ? `${name} : ${Math.round(per)} min de tableau par mois.` : `${name}.`];
    if (b?.recharge) rules.push(`Tes minutes reviennent le ${dateLabel(b.recharge)}.`);
    if (b?.fin) rules.push(`Renouvellement le ${dateLabel(b.fin)}.`);
    return { ...out, rules };
  }
  const recharge = b?.recharge ?? nextMonday(today);
  if (b?.periode === "offertes") {
    return { ...out, rules: [`Tes ${grid.gratuit.offertes} min de tableau offertes d'abord, puis ${weekly} min de tableau par semaine (non cumulables).`] };
  }
  return { ...out, rules: [`${weekly} min de tableau par semaine, non cumulables.`, back(recharge)] };
}
