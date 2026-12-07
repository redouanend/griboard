// S13y: the tuning recording (?dev=1, « Enregistrer 60 s ») and its replay. The file keeps the
// sound of the microphone as the recognition receives it, the levels read every 50 ms, what
// the application said, every transcript and the `[barge]` events, all timed from the start.
// `replay` runs the levels through the voice detector and the transcripts through the echo
// filter and the cut gate, with the thresholds of the code as it is now: the thresholds are
// tuned on real recordings (docs/recette/micro-locales/, never pushed), not on simulated ones.
import { BargeGate, meaningful, RoomLevel, VoiceDetector, DEFAULT_TUNING } from "./interrupt";
import { SpokenLog, studentFilter } from "./spoken";

export const RECORD_MS = 60_000;

export interface MicRecording {
  version: 1;
  startedAt: string; // ISO date
  durationMs: number;
  mime: string;
  audio: string; // base64, "" when the browser could not record
  levels: [t: number, rms: number, threshold: number, tutor: 0 | 1][];
  said: { t: number; end: number | null; text: string }[]; // what the application said
  heard: { t: number; rec: number; text: string }[]; // each transcript, raw (`rec`: which recognition)
  events: { t: number; what: string; detail: string }[]; // the [barge] journal
}

export interface ReplayLine {
  t: number; // ms from the start
  kind: "voix" | "écho" | "attend" | "coupe" | "coupe (fin de parole)" | "rien";
  text: string;
}

export interface Replay {
  lines: ReplayLine[];
  voices: number; // voices detected with the thresholds of now
  cuts: number;
  echoes: number;
  noise: number; // the background noise at the end
  quiet: number; // the threshold in the quiet at the end
  peakTutor: number; // the loudest level while the application spoke (its echo in the microphone)
  recordedCuts: number; // what happened when it was recorded
}

/** What the code of now decides on a recording. */
export function replay(rec: MicRecording): Replay {
  const lines: ReplayLine[] = [];
  // 1. the levels through the detector
  const room = new RoomLevel();
  const detector = new VoiceDetector(DEFAULT_TUNING.level, DEFAULT_TUNING.minMs, DEFAULT_TUNING.factor);
  let voices = 0;
  let peakTutor = 0;
  for (const [t, level, , tutor] of rec.levels) {
    const speaking = tutor === 1;
    room.feed(level, speaking);
    if (speaking && level > peakTutor) peakTutor = level;
    const threshold = room.threshold(speaking, DEFAULT_TUNING);
    if (detector.feed(level, t, speaking, threshold)) {
      voices++;
      lines.push({ t, kind: "voix", text: `niveau ${level.toFixed(4)} ≥ seuil ${threshold.toFixed(4)}${speaking ? " (le tuteur parle)" : ""}` });
    }
  }
  // 2. the transcripts through the echo filter and the cut gate
  let now = 0;
  const log = new SpokenLog(() => now);
  type Step = { t: number; run: () => void };
  const steps: Step[] = [];
  const speaking = (t: number) => rec.said.some((s) => s.t <= t && (s.end === null || s.end > t));
  for (const s of rec.said) {
    let done: (() => void) | null = null;
    steps.push({ t: s.t, run: () => (done = log.start(s.text)) });
    if (s.end !== null) steps.push({ t: s.end, run: () => done?.() });
  }
  let cuts = 0;
  let echoes = 0;
  const recs = [...new Set(rec.heard.map((h) => h.rec))];
  for (const id of recs) {
    const mine = rec.heard.filter((h) => h.rec === id);
    const gate = new BargeGate();
    let cut = false;
    const filter = studentFilter(log, () => "", (words) => {
      echoes++;
      lines.push({ t: now, kind: "écho", text: words });
    });
    mine.forEach((h, i) => {
      steps.push({
        t: h.t,
        run: () => {
          const words = filter(h.text);
          const last = i === mine.length - 1;
          if (words && !cut) {
            if (gate.feed(words, h.t, speaking(h.t))) {
              cut = true;
              cuts++;
              lines.push({ t: h.t, kind: "coupe", text: words });
            } else if (last && meaningful(words).length) {
              cuts++; // S13y: never thrown away: it cuts at the end of the speech
              lines.push({ t: h.t, kind: "coupe (fin de parole)", text: words });
            } else lines.push({ t: h.t, kind: "attend", text: words });
          } else if (!words && last && !cut) lines.push({ t: h.t, kind: "rien", text: h.text });
        },
      });
    });
  }
  steps.sort((a, b) => a.t - b.t);
  for (const s of steps) {
    now = s.t;
    s.run();
  }
  lines.sort((a, b) => a.t - b.t);
  const quiet = room.threshold(false, DEFAULT_TUNING);
  return {
    lines, voices, cuts, echoes, noise: room.noise, quiet, peakTutor,
    recordedCuts: rec.events.filter((e) => e.what.startsWith("cut")).length,
  };
}

/** The replay as text (the command prints it). */
export function replayText(rec: MicRecording): string {
  const r = replay(rec);
  const s = (ms: number) => `${(ms / 1000).toFixed(2).padStart(6)} s`;
  const head = [
    `Enregistrement du ${rec.startedAt}, ${(rec.durationMs / 1000).toFixed(1)} s, ${rec.levels.length} niveaux, ${rec.heard.length} transcriptions, ${rec.said.length} phrases de l'application.`,
    `Bruit de fond : ${r.noise.toFixed(4)} ; seuil au calme : ${r.quiet.toFixed(4)} ; niveau le plus fort pendant que l'application parle (son écho dans le micro) : ${r.peakTutor.toFixed(4)}.`,
    `Avec le code d'aujourd'hui : ${r.voices} voix détectées, ${r.echoes} échos écartés, ${r.cuts} coupures. À l'enregistrement : ${r.recordedCuts} coupures.`,
    "",
  ];
  return [...head, ...r.lines.map((l) => `${s(l.t)}  ${l.kind.padEnd(22)} ${l.text}`)].join("\n");
}
