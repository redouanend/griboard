// Blind listening of the voice samples (S11, page /dev/voix): notes kept in the browser,
// exported as JSON, averaged per voice once the key is revealed.

export const CRITERIA = [
  { key: "naturel", label: "Naturel" },
  { key: "prononciation", label: "Prononciation" },
  { key: "envie", label: "Envie d'écouter 5 min" },
] as const;
/** SV2: a whole lesson heard blind after M2: naturel, clarté, maths bien lues. */
export const LECON2_SERIES = "lecon-2";
/** SV3: the tutors' voices on Inworld (a short passage of the same lesson), same notes. */
export const TUTEURS_INWORLD_SERIES = "tuteurs-inworld";
/** SV4: Gemini Flash-Lite with a tutor's tone: the same passage, then two reactions said with an emotion. */
export const TUTEURS2_SERIES = "tuteurs-2";
/** The series heard as a lesson: naturel, clarté, maths bien lues; cost and first sound. */
export const LESSON_SERIES: readonly string[] = [LECON2_SERIES, TUTEURS_INWORLD_SERIES, TUTEURS2_SERIES];
export const LECON2_CRITERIA = [
  { key: "naturel", label: "Naturel" },
  { key: "clarte", label: "Clarté" },
  { key: "maths", label: "Maths bien lues" },
] as const;
/** SV4: « tuteurs-2 » adds a note for the two reactions (lively, the emotion right). */
export const TUTEURS2_CRITERIA = [...LECON2_CRITERIA, { key: "vivant", label: "Réactions vivantes" }] as const;
export type Criterion =
  | (typeof CRITERIA)[number]["key"]
  | (typeof LECON2_CRITERIA)[number]["key"]
  | (typeof TUTEURS2_CRITERIA)[number]["key"];
export type CriterionDef = { readonly key: Criterion; readonly label: string };
const ALL_KEYS: Criterion[] = [...new Set([...CRITERIA, ...TUTEURS2_CRITERIA].map((c) => c.key))];

/** The notes asked for a series (SV2: « lecon-2 » has its own three; SV3: « tuteurs-inworld » too;
 * SV4: « tuteurs-2 » one more, for the reactions). */
export function criteriaFor(serie: string): readonly CriterionDef[] {
  if (serie === TUTEURS2_SERIES) return TUTEURS2_CRITERIA;
  return LESSON_SERIES.includes(serie) ? LECON2_CRITERIA : CRITERIA;
}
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
  premier_son_s?: number; // SV2: wait before the first sound (call of the 1st sentence)
  attente_mediane_s?: number; // SV2: median wait of a sentence
  cout_par_min_usd?: number; // SV2: real cost per minute of speech
  reaction_premier_son_s?: number; // SV4: first sound of a short adapted reaction (median)
  reaction_premier_son_max_s?: number; // SV4: the longest of the reactions
}

const comma = (v: number, digits: number) => v.toFixed(digits).replace(".", ",");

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
export function priceText(
  entry: Pick<
    KeyEntry,
    "prix" | "cout_lecon_usd" | "calcul_par_s" | "cout_par_min_usd" | "premier_son_s" | "attente_mediane_s" | "reaction_premier_son_s" | "reaction_premier_son_max_s"
  >,
): string {
  if (entry.cout_lecon_usd !== undefined) return lessonCostText(entry);
  const calc = entry.calcul_par_s !== undefined ? `${comma(entry.calcul_par_s, 2)} s de calcul par s de son` : "";
  // SV2: the cost per minute of speech and the wait before the first sound
  const perMin = entry.cout_par_min_usd !== undefined ? `${comma(entry.cout_par_min_usd, 4)} $ / min de parole` : "";
  const first = entry.premier_son_s !== undefined ? `premier son ${comma(entry.premier_son_s, 2)} s` : "";
  const median = entry.attente_mediane_s !== undefined ? `attente médiane ${comma(entry.attente_mediane_s, 2)} s` : "";
  // SV4: a short adapted reaction, said live right after the answer
  const reaction =
    entry.reaction_premier_son_s !== undefined
      ? `réaction : premier son ${comma(entry.reaction_premier_son_s, 2)} s` +
        (entry.reaction_premier_son_max_s !== undefined ? ` (max ${comma(entry.reaction_premier_son_max_s, 2)} s)` : "")
      : "";
  return [entry.prix ?? "", calc, perMin, first, median, reaction].filter(Boolean).join(" · ");
}

/** « mots horodatés », « mots horodatés (estimés) » or « sans horodatage ». */
export function timingsText(entry: Pick<KeyEntry, "mots_horodates" | "horodatage">): string {
  // SV2: a voice without word timings (Voxtral) is estimated by the player
  if (entry.horodatage === "estimé") return "mots horodatés (estimés)";
  return entry.mots_horodates ? "mots horodatés" : "sans horodatage";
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
      for (const key of ALL_KEYS) {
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

export function isComplete(note: Note | undefined, criteria: readonly CriterionDef[] = CRITERIA): boolean {
  return !!note && criteria.every(({ key }) => typeof note[key] === "number");
}

export interface VoiceScore {
  voix: string;
  libelle: string;
  echantillons: number;
  notes: number; // samples with at least one note
  moyennes: Partial<Record<Criterion, number | null>>;
  total: number | null; // mean of the three means
  cout?: string; // S13f: price and cost per lesson (Gribou's series)
}

/** Means per voice and criterion, best first (voices without notes last). */
export function scores(
  samples: Sample[],
  notes: Notes,
  key: Record<string, KeyEntry>,
  criteria: readonly CriterionDef[] = CRITERIA,
): VoiceScore[] {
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
    const moyennes: Partial<Record<Criterion, number | null>> = {};
    for (const { key: c } of criteria) {
      const vals = codes.map((code) => notes[code]?.[c]).filter((v): v is number => typeof v === "number");
      moyennes[c] = vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : null;
    }
    const means = Object.values(moyennes).filter((v): v is number => typeof v === "number");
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
      // SV2: each series ranked on its own notes
      ...(key
        ? {
            classement: [...new Set(samples.map((s) => s.serie))].flatMap((serie) =>
              scores(
                samples.filter((s) => s.serie === serie),
                notes,
                key,
                criteriaFor(serie),
              ).map((r) => ({ serie, ...r })),
            ),
          }
        : {}),
    },
    null,
    1,
  );
}
