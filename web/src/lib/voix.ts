// Blind listening of the voice samples (S11, page /dev/voix): notes kept in the browser,
// exported as JSON, averaged per voice once the key is revealed.

export const CRITERIA = [
  { key: "naturel", label: "Naturel" },
  { key: "prononciation", label: "Prononciation" },
  { key: "envie", label: "Envie d'écouter 5 min" },
] as const;
export type Criterion = (typeof CRITERIA)[number]["key"];
export type Note = Partial<Record<Criterion, number>>;
export type Notes = Record<string, Note>; // by sample code

export interface Sample {
  code: string;
  fichier: string;
  serie: string;
  phrase: string;
  texte: string;
}

export interface KeyEntry {
  voix: string;
  libelle: string;
  fournisseur: string;
  modele: string;
  timbre: string;
  duree_s: number;
  cout_usd: number;
  mots_horodates: number;
  prix?: string; // S13f: Gribou's series only
  cout_lecon_usd?: number;
  horodatage?: "natif" | "estimé"; // SV1: series « libres »
  calcul_par_s?: number; // SV1: compute seconds per second of audio (local voices)
}

/** S13f: « 15 $ / million de caractères · ≈ 0,0045 $ par leçon (8 % d'une leçon) ». */
export const LESSON_COST_USD = 0.06;
export function lessonCostText(entry: Pick<KeyEntry, "prix" | "cout_lecon_usd">): string {
  if (entry.cout_lecon_usd === undefined) return "";
  const per = entry.cout_lecon_usd;
  const share = Math.round((per / LESSON_COST_USD) * 100);
  const warn = per > LESSON_COST_USD * 0.05 ? " ⚠ plus de 5 %" : "";
  return `${entry.prix ? entry.prix + " · " : ""}≈ ${per.toFixed(4).replace(".", ",")} $ par leçon (${share} % d'une leçon${warn})`;
}

/** SV1: the price of a sample after « Révéler »: per lesson (Gribou), or the price and the
 * compute time per second of audio (local voices, « libres »). */
export function priceText(entry: Pick<KeyEntry, "prix" | "cout_lecon_usd" | "calcul_par_s">): string {
  if (entry.cout_lecon_usd !== undefined) return lessonCostText(entry);
  const calc = entry.calcul_par_s !== undefined ? `${entry.calcul_par_s.toFixed(2).replace(".", ",")} s de calcul par s de son` : "";
  return [entry.prix ?? "", calc].filter(Boolean).join(" · ");
}

/** « mots horodatés », « mots horodatés (estimés) » or « sans horodatage ». */
export function timingsText(entry: Pick<KeyEntry, "mots_horodates" | "horodatage">): string {
  if (!entry.mots_horodates) return "sans horodatage";
  return entry.horodatage === "estimé" ? "mots horodatés (estimés)" : "mots horodatés";
}

export function storageKey(simulated: boolean): string {
  return simulated ? "griboard-voix-notes-simule" : "griboard-voix-notes";
}

export function parseNotes(raw: string | null): Notes {
  if (!raw) return {};
  try {
    const data = JSON.parse(raw);
    if (!data || typeof data !== "object" || Array.isArray(data)) return {};
    const out: Notes = {};
    for (const [code, note] of Object.entries(data as Record<string, unknown>)) {
      if (!note || typeof note !== "object") continue;
      const clean: Note = {};
      for (const { key } of CRITERIA) {
        const v = (note as Record<string, unknown>)[key];
        if (typeof v === "number" && v >= 1 && v <= 5) clean[key] = Math.round(v);
      }
      out[code] = clean;
    }
    return out;
  } catch {
    return {};
  }
}

export function setNote(notes: Notes, code: string, criterion: Criterion, value: number | null): Notes {
  const note = { ...(notes[code] ?? {}) };
  if (value === null) delete note[criterion];
  else note[criterion] = value;
  return { ...notes, [code]: note };
}

export function isComplete(note: Note | undefined): boolean {
  return !!note && CRITERIA.every(({ key }) => typeof note[key] === "number");
}

export interface VoiceScore {
  voix: string;
  libelle: string;
  echantillons: number;
  notes: number; // samples with at least one note
  moyennes: Record<Criterion, number | null>;
  total: number | null; // mean of the three means
  cout?: string; // S13f: price and cost per lesson (Gribou's series)
}

/** Means per voice and criterion, best first (voices without notes last). */
export function scores(samples: Sample[], notes: Notes, key: Record<string, KeyEntry>): VoiceScore[] {
  const byVoice = new Map<string, { libelle: string; cout: string; codes: string[] }>();
  for (const s of samples) {
    const entry = key[s.code];
    if (!entry) continue;
    const v = byVoice.get(entry.voix) ?? { libelle: entry.libelle, cout: priceText(entry), codes: [] };
    v.codes.push(s.code);
    byVoice.set(entry.voix, v);
  }
  const out: VoiceScore[] = [];
  for (const [voix, { libelle, cout, codes }] of byVoice) {
    const moyennes = {} as Record<Criterion, number | null>;
    for (const { key: c } of CRITERIA) {
      const vals = codes.map((code) => notes[code]?.[c]).filter((v): v is number => typeof v === "number");
      moyennes[c] = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
    }
    const means = Object.values(moyennes).filter((v): v is number => v !== null);
    out.push({
      voix,
      libelle,
      echantillons: codes.length,
      notes: codes.filter((code) => Object.keys(notes[code] ?? {}).length > 0).length,
      moyennes,
      total: means.length ? means.reduce((a, b) => a + b, 0) / means.length : null,
      ...(cout ? { cout } : {}),
    });
  }
  return out.sort((a, b) => (b.total ?? -1) - (a.total ?? -1) || a.voix.localeCompare(b.voix));
}

/** The exported file: the notes by code, and the key when it was revealed. */
export function exportJson(samples: Sample[], notes: Notes, key: Record<string, KeyEntry> | null): string {
  return JSON.stringify(
    {
      exporte_le: new Date().toISOString(),
      notes: samples
        .filter((s) => notes[s.code])
        .map((s) => ({ code: s.code, serie: s.serie, phrase: s.phrase, ...notes[s.code], ...(key?.[s.code] ? { voix: key[s.code].voix } : {}) })),
      ...(key ? { classement: scores(samples, notes, key) } : {}),
    },
    null,
    1,
  );
}
