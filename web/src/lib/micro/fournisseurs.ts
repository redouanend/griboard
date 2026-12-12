// STT1: the two stream providers, seen from the browser (the same protocols as
// api/app/providers/stt_flux.py). The API gives a ticket (URL, WebSocket protocols carrying a
// temporary token, first message): never the provider's key.

export type StreamProvider = "soniox" | "mistral-flux";

export interface Ticket {
  fournisseur: StreamProvider;
  url: string;
  protocoles: string[];
  debut: Record<string, unknown>;
  expire_s: number;
  taux?: number;
}

/** What an answer of the provider says, for one utterance. */
export interface Heard {
  text: string; // all the words so far
  provisional: boolean; // some words may still change
  end: boolean; // the provider says the student stopped (endpoint)
  final: boolean; // the text is final (after the end, or after we asked to finalize)
  error?: string;
}

export interface Protocol {
  start(t: Ticket): string;
  audio(pcm: Int16Array): string | ArrayBuffer;
  /** Messages that ask for the final text now (our own detection decided the end). */
  finalize(): string[];
  /** Messages that close the stream once the text is final. */
  close(): string[];
  read(data: string): Heard | null;
}

function base64(bytes: Uint8Array): string {
  let s = "";
  for (let i = 0; i < bytes.length; i += 0x8000) s += String.fromCharCode(...bytes.subarray(i, i + 0x8000));
  return btoa(s);
}

const bytesOf = (pcm: Int16Array) => new Uint8Array(pcm.buffer, pcm.byteOffset, pcm.byteLength);
const tidy = (s: string) => s.replace(/\s+/g, " ").trim();

/** Soniox: tokens final or not; `<end>` (endpoint) and `<fin>` (after `finalize`) are markers. */
export function soniox(): Protocol {
  let finals = "";
  return {
    start: (t) => JSON.stringify(t.debut),
    audio: (pcm) => bytesOf(pcm).slice().buffer,
    finalize: () => [JSON.stringify({ type: "finalize" })],
    close: () => [""],
    read(data) {
      let msg: { tokens?: { text?: string; is_final?: boolean }[]; error_code?: number; error_message?: string; finished?: boolean };
      try {
        msg = JSON.parse(data);
      } catch {
        return null;
      }
      if (msg.error_code) return { text: tidy(finals), provisional: false, end: false, final: false, error: `soniox ${msg.error_code}` };
      let provisional = "";
      let end = false;
      let fin = false;
      for (const t of msg.tokens ?? []) {
        const text = t.text ?? "";
        if (text === "<end>") end = true;
        else if (text === "<fin>") fin = true;
        else if (t.is_final) finals += text;
        else provisional += text;
      }
      return { text: tidy(finals + provisional), provisional: !!provisional.trim(), end, final: end || fin || !!msg.finished };
    },
  };
}

/** Voxtral Realtime: deltas never corrected, `turn.end`, then `transcription.done`. */
export function mistralFlux(): Protocol {
  let text = "";
  let ended = false;
  return {
    start: (t) => JSON.stringify(t.debut),
    audio: (pcm) => JSON.stringify({ type: "input_audio.append", audio: base64(bytesOf(pcm)) }),
    finalize: () => [JSON.stringify({ type: "input_audio.end" })],
    close: () => [],
    read(data) {
      let msg: { type?: string; text?: string; error?: { message?: string; code?: unknown } };
      try {
        msg = JSON.parse(data);
      } catch {
        return null;
      }
      if (msg.type === "error") return { text: tidy(text), provisional: false, end: false, final: false, error: `mistral ${String(msg.error?.code ?? "")}` };
      if (msg.type === "transcription.text.delta") {
        text += msg.text ?? "";
        return { text: tidy(text), provisional: !ended, end: false, final: false };
      }
      if (msg.type === "turn.end") {
        ended = true;
        return { text: tidy(text), provisional: false, end: true, final: false };
      }
      if (msg.type === "turn.start" || msg.type === "turn.resume") ended = false;
      if (msg.type === "transcription.done") {
        text = msg.text ?? text;
        return { text: tidy(text), provisional: false, end: true, final: true };
      }
      return null;
    },
  };
}

export function protocolOf(t: Ticket): Protocol | null {
  if (t.fournisseur === "soniox") return soniox();
  if (t.fournisseur === "mistral-flux") return mistralFlux();
  return null;
}
