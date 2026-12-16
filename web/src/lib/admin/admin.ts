// B0h: the full /admin page (DECISIONS 10/12 01 h): what `GET /admin/tableau` answers (the API
// checks ADMIN_EMAILS), and the simple sort and search of the students' table.
import { apiPath } from "@/lib/api";

export type Windows = { jour: number; mois: number; total: number };

export interface StudentRow {
  id: string;
  email: string;
  /** A1: an account of ADMIN_EMAILS (minutes not limited, cost counted). */
  admin?: boolean;
  prenom: string;
  inscrit: string | null;
  visite: string | null;
  offre: string;
  offre_nom: string;
  fin: string | null;
  resiliation: boolean;
  lecons: number;
  minutes_mois: number;
  minutes_total: number;
  minutes_restantes: number;
  cout_usd: Windows;
  ca_eur: number;
  marge_eur: number;
}

/** P1: the costs followed over one window (today, or the last 7 days). */
export interface Follow {
  depuis: string;
  jetons_par_role: Record<string, { entree: number; cache: number; sortie: number; total: number; cout_usd: number }>;
  etapes: number;
  etapes_escaladees: number;
  part_escalade: number | null;
  alerte_escalade: boolean;
  phrases_voix: number;
  phrases_cache: number;
  part_cache_voix: number | null;
  lecons: number;
  minutes_lecon: number;
  cout_lecons_usd: number;
  cout_minute_usd: number | null;
  hors_contrat: number;
  /** STT1: minutes of audio sent to the speech recognition (stream or recording). Absent from
   * an older API. */
  stt_minutes_envoyees?: number;
  /** F2: the starts (lessons started), those refused (an answer of the start refused by the
   * code). R26: the exact time lost by the starts refused kept in the database
   * (`temps_perdu_mesures` of them; older ones have none). Absent from an older API. */
  departs?: number;
  departs_refuses?: number;
  part_departs_refuses?: number | null;
  temps_perdu_departs_s?: number;
  temps_perdu_par_refus_s?: number | null;
  temps_perdu_mesures?: number;
}

/** F2: the starts refused of one window, in French: « 1/4 (25 %) · 13,0 s perdues (13,0 s par refus) »
 * (R26: the exact times, « , mesuré sur N » when some starts refused have none). */
export function startsLine(f: Follow): string {
  if (!f.departs) return "—";
  const share = `${f.departs_refuses ?? 0}/${f.departs} (${percent(f.part_departs_refuses ?? null)})`;
  if (!f.departs_refuses) return share;
  const s = (v: number) => `${v.toFixed(1).replace(".", ",")} s`;
  const measured = f.temps_perdu_mesures;
  if (measured === 0) return `${share} · temps perdu non mesuré`;
  const each = f.temps_perdu_par_refus_s == null ? "" : ` (${s(f.temps_perdu_par_refus_s)} par refus)`;
  // R26: some starts refused before the exact measure (migration 0021): said
  const part = measured !== undefined && measured < f.departs_refuses ? `, mesuré sur ${measured}` : "";
  return `${share} · ${s(f.temps_perdu_departs_s ?? 0)} perdues${each}${part}`;
}

export const FOLLOW_WINDOWS = [
  { key: "jour", label: "Aujourd'hui" },
  { key: "semaine", label: "7 derniers jours" },
] as const;

/** A share (0.123) as « 12,3 % »; none: « — ». */
export const percent = (v: number | null) => (v === null ? "—" : `${(Math.round(v * 1000) / 10).toString().replace(".", ",")} %`);

/** A number of tokens, short: 950, 12,3 k, 4,56 M. */
export function tokens(n: number): string {
  if (n < 1000) return String(n);
  if (n < 1_000_000) return `${(Math.round(n / 100) / 10).toString().replace(".", ",")} k`;
  return `${(Math.round(n / 10_000) / 100).toString().replace(".", ",")} M`;
}

/** The roles of every window, the most expensive of the last 7 days first. */
export function rolesOf(follow: Record<string, Follow>): string[] {
  const week = follow.semaine?.jetons_par_role ?? {};
  const all = new Set(Object.values(follow).flatMap((f) => Object.keys(f?.jetons_par_role ?? {})));
  return [...all].sort((a, b) => (week[b]?.cout_usd ?? 0) - (week[a]?.cout_usd ?? 0) || a.localeCompare(b));
}

export interface CreditOut {
  fournisseur: string;
  refus: string; // ISO time of the refusal
}

/** R22: one line per provider out of credit, « Crédit épuisé chez gemini · refus à 14:32 » (Paris). */
export function creditLines(alerts: readonly CreditOut[] | undefined): string[] {
  return (alerts ?? []).map((a) => {
    const at = new Date(a.refus);
    const hour = Number.isNaN(at.getTime())
      ? ""
      : ` · refus à ${at.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", timeZone: "Europe/Paris" })}`;
    return `Crédit épuisé chez ${a.fournisseur}${hour}`;
  });
}

export interface Board {
  jour: string;
  eleves: StudentRow[];
  abonnes: { total: number; par_offre: Record<string, number> };
  chiffre_affaires: {
    recettes: Windows;
    remboursements: Windows;
    net: Windows;
    par_offre: Record<string, Windows & { nom: string }>;
    paiements: number;
    frais_stripe_eur: number;
  };
  cout: {
    usd: Windows;
    hors_lecons_usd: Windows;
    /** A1: the cost of the admins' lessons (counted in `usd` too). */
    admin_usd?: Windows;
    minutes: Windows;
    par_minute_usd: { jour: number | null; mois: number | null; total: number | null };
    plafond_jour_usd: number;
  };
  marge_eur: number;
  suivi?: { jour: Follow; semaine: Follow; seuil_escalade: number };
  /** R22: the voice providers out of credit while their 10-min pause runs (empty: all is well). */
  credit_epuise?: CreditOut[];
  reglages: { eur_par_usd: number; cotisations: number; stripe_pourcent: number; stripe_fixe_cents: number };
}

export type SortKey = "email" | "prenom" | "inscrit" | "visite" | "offre" | "fin" | "minutes_total" | "minutes_restantes" | "cout" | "ca_eur" | "marge_eur";

export const COLUMNS: readonly { key: SortKey; label: string; numeric?: boolean }[] = [
  { key: "email", label: "E-mail" },
  { key: "prenom", label: "Prénom" },
  { key: "inscrit", label: "Inscription" },
  { key: "visite", label: "Dernière visite" },
  { key: "offre", label: "Offre" },
  { key: "fin", label: "Fin de période" },
  { key: "minutes_total", label: "Minutes utilisées", numeric: true },
  { key: "minutes_restantes", label: "Restantes", numeric: true },
  { key: "cout", label: "Coût (jour · mois · total)", numeric: true },
  { key: "ca_eur", label: "CA", numeric: true },
  { key: "marge_eur", label: "Marge", numeric: true },
];

function value(row: StudentRow, key: SortKey): string | number {
  if (key === "cout") return row.cout_usd.total;
  if (key === "offre") return row.offre_nom;
  const v = row[key];
  return v ?? "";
}

/** The rows sorted on `key` (numbers and ISO dates both compare as they should). */
export function sortRows(rows: readonly StudentRow[], key: SortKey, ascending: boolean): StudentRow[] {
  const sign = ascending ? 1 : -1;
  return [...rows].sort((a, b) => {
    const x = value(a, key);
    const y = value(b, key);
    const order = typeof x === "number" && typeof y === "number" ? x - y : String(x).localeCompare(String(y), "fr");
    return sign * order || a.email.localeCompare(b.email);
  });
}

/** The rows whose e-mail, first name or offer contains every word of `query` (case and
 * accents ignored). */
export function searchRows(rows: readonly StudentRow[], query: string): StudentRow[] {
  const fold = (s: string) => s.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
  const words = fold(query).split(/\s+/).filter(Boolean);
  if (!words.length) return [...rows];
  return rows.filter((r) => {
    const text = fold(`${r.email} ${r.prenom} ${r.offre_nom}${r.resiliation ? " resiliation" : ""}`);
    return words.every((w) => text.includes(w));
  });
}

export const eur = (v: number) => `${v.toFixed(2).replace(".", ",")} €`;
export const usd = (v: number, digits = 2) => `${v.toFixed(digits)} $`;
export const day = (iso: string | null) => (iso ? new Date(iso).toLocaleDateString("fr-FR") : "—");

export type Answer = { ok: true; board: Board } | { ok: false; message: string };

export async function fetchBoard(fetcher: typeof fetch = fetch): Promise<Answer> {
  try {
    const res = await fetcher(apiPath("admin/tableau"), { credentials: "same-origin", cache: "no-store" });
    if (res.ok) return { ok: true, board: (await res.json()) as Board };
    if (res.status === 401 || res.status === 403) return { ok: false, message: "Page réservée." };
    // R32: the database not up to date (a migration not applied): the API says what to do
    const body = (await res.json().catch(() => null)) as { code?: unknown; detail?: unknown } | null;
    if (body?.code === "migration" && typeof body.detail === "string") return { ok: false, message: body.detail };
    return { ok: false, message: `Erreur ${res.status}.` };
  } catch {
    return { ok: false, message: "L'API ne répond pas." };
  }
}
