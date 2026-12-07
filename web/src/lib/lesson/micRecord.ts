// S13y: the tuning recording of ?dev=1 (« Enregistrer 60 s »): the sound of the microphone as
// the recognition receives it (the stream of the voice watch, echo cancellation on), with the
// levels, what the application said, every transcript and the [barge] events. The file is
// downloaded on the computer (docs/recette/micro-locales/, ignored by git); nothing is sent.
import { RECORD_MS, type MicRecording } from "./micReplay";
import type { MicReading } from "./interrupt";
import type { SpokenLog } from "./spoken";

export interface MicRecorder {
  level: (r: MicReading) => void;
  heard: (text: string, rec: number) => void;
  event: (what: string, detail: string) => void;
  stop: () => void; // before the end: the file is made at once
}

interface RecorderLike {
  mimeType: string;
  state: string;
  ondataavailable: ((e: { data: Blob }) => void) | null;
  onstop: (() => void) | null;
  start(): void;
  stop(): void;
}

const base64 = (blob: Blob): Promise<string> =>
  new Promise((resolve) => {
    const r = new FileReader();
    r.onload = () => resolve(String(r.result).split(",")[1] ?? "");
    r.onerror = () => resolve("");
    r.readAsDataURL(blob);
  });

export function recordingName(d = new Date()): string {
  const p = (n: number) => String(n).padStart(2, "0");
  return `micro-${d.getFullYear()}${p(d.getMonth() + 1)}${p(d.getDate())}-${p(d.getHours())}${p(d.getMinutes())}${p(d.getSeconds())}.json`;
}

/** Starts a recording of `ms`; `onDone` gets the file's content when it ends. */
export function startMicRecording(stream: MediaStream | null, log: SpokenLog, onDone: (rec: MicRecording) => void, ms = RECORD_MS): MicRecorder {
  const t0 = performance.now();
  const t = () => Math.round(performance.now() - t0);
  const rec: MicRecording = { version: 1, startedAt: new Date().toISOString(), durationMs: 0, mime: "", audio: "", levels: [], said: [], heard: [], events: [] };
  // what is being said when it starts, then each sentence as it starts and ends
  for (const text of log.recent(0)) rec.said.push({ t: 0, end: null, text });
  const open = new Map<object, MicRecording["said"][number]>();
  const unwatch = log.watch((line, text, ended) => {
    if (!ended) {
      const entry = { t: t(), end: null, text };
      open.set(line, entry);
      rec.said.push(entry);
    } else {
      const entry = open.get(line);
      if (entry) entry.end = t();
      else rec.said.filter((s) => s.end === null && s.text === text).forEach((s) => (s.end = t()));
    }
  });
  const chunks: Blob[] = [];
  let media: RecorderLike | null = null;
  try {
    const Ctor = (window as unknown as { MediaRecorder?: new (s: MediaStream) => RecorderLike }).MediaRecorder;
    if (stream && Ctor) {
      media = new Ctor(stream);
      media.ondataavailable = (e) => chunks.push(e.data);
      media.start();
    }
  } catch {
    media = null;
  }
  let over = false;
  const finish = () => {
    if (over) return;
    over = true;
    window.clearTimeout(timer);
    unwatch();
    rec.durationMs = t();
    const end = async () => {
      if (chunks.length) {
        rec.mime = (media?.mimeType || "audio/webm").split(";")[0]!;
        rec.audio = await base64(new Blob(chunks, { type: rec.mime }));
      }
      onDone(rec);
    };
    if (media && media.state === "recording") {
      media.onstop = () => void end();
      media.stop();
    } else void end();
  };
  const timer = window.setTimeout(finish, ms);
  return {
    level: (r) => {
      if (!over) rec.levels.push([t(), Number(r.rms.toFixed(5)), Number(r.threshold.toFixed(5)), r.tutorSpeaking ? 1 : 0]);
    },
    heard: (text, n) => {
      if (!over && text.trim()) rec.heard.push({ t: t(), rec: n, text });
    },
    event: (what, detail) => {
      if (!over) rec.events.push({ t: t(), what, detail });
    },
    stop: finish,
  };
}

/** The file downloaded by the browser. */
export function downloadRecording(rec: MicRecording): void {
  const url = URL.createObjectURL(new Blob([JSON.stringify(rec)], { type: "application/json" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = recordingName(new Date(rec.startedAt));
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 10_000);
}
