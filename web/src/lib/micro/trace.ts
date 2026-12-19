// MIC1: the microphone's stages, reported to the API (`POST /generation/fil/{id}/micro/trace`):
// the way chosen, the permission, the format, the audio context, a voice heard, the recording
// sent, an empty text, an error. Never audio, never the student's words: at the next trial on a
// real phone, the journal says where the microphone stops. At most TRACES_MAX per lesson.
import { browserFamily, isIOS } from "./ios";

export type MicStage =
  | "voie"
  | "demande"
  | "autorise"
  | "refuse"
  | "contexte"
  | "enregistre"
  | "voix"
  | "arret"
  | "envoye"
  | "texte"
  | "vide"
  | "debut"
  | "fin"
  | "erreur";

export type MicWay = "reconnaissance" | "enregistrement" | "flux" | "aucune";

export interface MicTraceDetail {
  voie?: MicWay;
  format?: string;
  erreur?: string;
  contexte?: string;
  ms?: number;
}

export interface MicTrace extends MicTraceDetail {
  etape: MicStage;
  ios: boolean;
  navigateur: string;
}

type Sink = (t: MicTrace) => void;
let sink: Sink | null = null;

export function setMicTraceSink(s: Sink | null) {
  sink = s;
}

/** Keeps what the API accepts (short, plain characters): never free text. */
const clean = (v: string | undefined, re: RegExp, max: number) => (v ? v.replace(re, "").slice(0, max) : undefined);

export function micTrace(etape: MicStage, detail: MicTraceDetail = {}): void {
  if (!sink) return;
  const t: MicTrace = { etape, ios: isIOS(), navigateur: browserFamily() };
  if (detail.voie) t.voie = detail.voie;
  const format = clean(detail.format?.toLowerCase(), /[^a-z0-9/;=.,\- ]/g, 48);
  if (format) t.format = format;
  const erreur = clean(detail.erreur, /[^A-Za-z0-9_\-. ]/g, 48);
  if (erreur) t.erreur = erreur;
  const contexte = clean(detail.contexte, /[^a-z-]/g, 16);
  if (contexte) t.contexte = contexte;
  if (detail.ms !== undefined) t.ms = Math.max(0, Math.min(600_000, Math.round(detail.ms)));
  try {
    sink(t);
  } catch {
    /* a trace never breaks the microphone */
  }
}

export const TRACES_MAX = 150;

/** The lesson's sink: posted to the API, at most TRACES_MAX. */
export function apiMicTrace(sessionId: string, fetcher: typeof fetch = (...a) => fetch(...a)): Sink {
  let sent = 0;
  const url = `/api/generation/fil/${sessionId}/micro/trace`;
  return (t) => {
    if (++sent > TRACES_MAX) return;
    void fetcher(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(t) }).catch(() => undefined);
  };
}
