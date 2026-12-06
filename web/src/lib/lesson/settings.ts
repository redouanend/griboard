// Settings of the student, kept in the browser (localStorage), read with care: a missing,
// unreadable or out-of-range value falls back to its default.
import { FONTS, DEFAULT_FONT } from "@/lib/board/fonts";
import { SPEEDS } from "@/lib/board/speeds";
import { FELT_DEFAULT_LEVEL } from "./felt";

export type ThemeSetting = "auto" | "light" | "dark";

export interface Settings {
  font: string; // key of FONTS
  speed: number; // one of SPEEDS
  subtitles: boolean;
  stepMode: boolean; // each beat waits for "Suivant"
  felt: number; // S11g2: volume of the felt-pen noise while drawing, 0..1 (0 = off)
  rough: number; // hand-drawn intensity, 0..1.5
  theme: ThemeSetting; // the interface (the board stays light paper, S08g)
  darkBoard: boolean; // "Tableau sombre": a dark board (the contrast checks of dark mode)
  thumbnails: boolean; // previous boards shown in the corner
  voice: boolean; // S11c « Voix »: the tutor speaks (off: estimated durations, nothing said)
  tutor: string; // S11d: id of the tutor ("": the default one of the API)
  name: string; // S11g « Ton prénom » (optional): « Bonjour {name} ! » (the account gives it, bloc J)
  micAuto: boolean; // S12: the microphone sends the answer after a short silence
  listen: boolean; // S13: continuous listening (the student cuts the tutor by speaking); 🎙️
  gribou: boolean; // S12b « Gribou pose les questions » (Interactif; off: the tutor asks)
  gribouLive: boolean; // S13t « Gribou répond en direct » (Gemini Live; off by default)
  gribouTon: GribouTone; // S13t: Gribou's tone (and Gemini voice) when it answers live
}

export type GribouTone = "copain" | "premier" | "prof";
export const GRIBOU_TONES: { id: GribouTone; label: string }[] = [
  { id: "copain", label: "Copain" },
  { id: "premier", label: "Premier de la classe" },
  { id: "prof", label: "Prof" },
];

export const DEFAULT_SETTINGS: Settings = {
  font: DEFAULT_FONT.key,
  speed: 1,
  subtitles: true,
  stepMode: false,
  felt: FELT_DEFAULT_LEVEL,
  rough: 1,
  theme: "auto",
  darkBoard: false,
  thumbnails: true,
  voice: true,
  tutor: "",
  name: "",
  micAuto: true,
  listen: true,
  gribou: true,
  gribouLive: false,
  gribouTon: "copain",
};

export const NAME_MAX = 30;

/** S11g: a first name as the tutor says it (letters, spaces, hyphens, apostrophes), or "". */
export function cleanName(raw: string): string {
  const name = raw.normalize("NFC").replace(/[^\p{L}\p{M}' -]/gu, "").replace(/\s+/g, " ").trim();
  return name.slice(0, NAME_MAX).trim();
}

export const SETTINGS_KEY = "griboard.reglages";

/** S08n: /scenario/preparer with the student's board font (the notebook's lines are cut with it). */
export function preparerUrl(font: string, partial = false): string {
  return `/api/scenario/preparer?police=${encodeURIComponent(font)}${partial ? "&partiel=1" : ""}`;
}
export const SETTINGS_VERSION = 2; // S08g: Caveat by default, light board
const OLD_DEFAULT_FONT = "ShadowsIntoLightTwo";

/** Keep only the valid fields of `raw` over the defaults. */
export function sanitizeSettings(raw: unknown): Settings {
  const out = { ...DEFAULT_SETTINGS };
  if (!raw || typeof raw !== "object" || Array.isArray(raw)) return out;
  const r = raw as Record<string, unknown>;
  if (typeof r.font === "string" && FONTS.some((f) => f.key === r.font)) out.font = r.font;
  // S08g: Caveat became the default; a font kept from before (the old default) follows it
  if (r.v !== SETTINGS_VERSION && r.font === OLD_DEFAULT_FONT) out.font = DEFAULT_FONT.key;
  if (typeof r.speed === "number" && SPEEDS.includes(r.speed)) out.speed = r.speed;
  for (const k of ["subtitles", "stepMode", "thumbnails", "darkBoard", "voice", "micAuto", "gribou", "listen", "gribouLive"] as const) {
    if (typeof r[k] === "boolean") out[k] = r[k] as boolean;
  }
  // S11g2: the slider replaced the box « Bruit du feutre » (a box left unticked: off)
  if (typeof r.felt === "number" && Number.isFinite(r.felt) && r.felt >= 0 && r.felt <= 1) out.felt = r.felt;
  else if (r.sound === false) out.felt = 0;
  if (typeof r.rough === "number" && Number.isFinite(r.rough) && r.rough >= 0 && r.rough <= 1.5) out.rough = r.rough;
  if (typeof r.tutor === "string" && /^[a-z]{0,24}$/.test(r.tutor)) out.tutor = r.tutor;
  if (typeof r.name === "string") out.name = cleanName(r.name);
  if (GRIBOU_TONES.some((t) => t.id === r.gribouTon)) out.gribouTon = r.gribouTon as GribouTone;
  if (r.theme === "auto" || r.theme === "light" || r.theme === "dark") out.theme = r.theme;
  return out;
}

type Store = Pick<Storage, "getItem" | "setItem">;

export function loadSettings(store: Store | null | undefined): Settings {
  try {
    const text = store?.getItem(SETTINGS_KEY);
    return sanitizeSettings(text ? JSON.parse(text) : null);
  } catch {
    return { ...DEFAULT_SETTINGS }; // storage refused (private mode) or unreadable JSON
  }
}

export function saveSettings(store: Store | null | undefined, s: Settings): void {
  try {
    store?.setItem(SETTINGS_KEY, JSON.stringify({ ...s, v: SETTINGS_VERSION }));
  } catch {
    // storage full or refused: the settings only last for this visit
  }
}
