// B0h: the full /admin page (DECISIONS 10/12 01 h): what `GET /admin/tableau` answers (the API
// checks ADMIN_EMAILS), and the simple sort and search of the students' table.
import { apiPath } from "@/lib/api";

export type Windows = { jour: number; mois: number; total: number };

export interface StudentRow {
  id: string;
  email: string;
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
    minutes: Windows;
    par_minute_usd: { jour: number | null; mois: number | null; total: number | null };
    plafond_jour_usd: number;
  };
  marge_eur: number;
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
    return { ok: false, message: res.status === 401 || res.status === 403 ? "Page réservée." : `Erreur ${res.status}.` };
  } catch {
    return { ok: false, message: "L'API ne répond pas." };
  }
}
