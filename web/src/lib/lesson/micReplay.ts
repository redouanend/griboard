// S13y: the tuning recording (?dev=1, « Enregistrer 60 s ») and its replay. The file keeps the
// sound of the microphone as the recognition receives it, the levels read every 50 ms, what
// the application said, every transcript and the `[barge]` events, all timed from the start.
// `replay` runs the levels through the voice detector and the transcripts through the echo
// filter and the cut gate, with the thresholds of the code as it is now: the thresholds are
// tuned on real recordings (docs/recette/micro-locales/, never pushed), not on simulated ones.
import { cutsTutor, meaningful, RoomLevel, speechEndMs, VoiceDetector, DEFAULT_TUNING } from "./interrupt";
import { DEFAULT_END_TUNING, speechEnd, type EndTuning } from "./endpoint";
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
  kind: "voix" | "écho" | "attend" | "coupe" | "coupe (fin de parole)" | "rien" | "fin de parole" | "fin trop tôt";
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
  // SN4: the end of speech of each recognition, with the delays of now and those of before SN4
  ends: number; // recognitions that heard words
  endMs: number; // mean wait after the last words (ms)
  endMsBefore: number; // the same with the rule of S13x
  early: number; // pauses inside a sentence longer than the wait: the speech would be cut there
  earlyBefore: number;
}

/** SN4: the end of speech of one recognition. The file keeps no « final » flag: the last
 * transcript of a recognition is taken as final, the others as provisional. A pause between
 * two transcripts longer than the wait at the first one would have ended the speech there. */
export function replayEnds(heard: { t: number; text: string }[], tuning: EndTuning = DEFAULT_END_TUNING) {
  let early = 0;
  let earlyBefore = 0;
  const lines: ReplayLine[] = [];
  heard.forEach((h, i) => {
    const last = i === heard.length - 1;
    const d = speechEnd(h.text, { final: last, tuning });
    const before = speechEndMs(h.text);
    if (last) {
      lines.push({ t: h.t, kind: "fin de parole", text: `attente ${d.ms} ms (${d.why}) ; avant SN4 : ${before} ms — « ${h.text} »` });
      return;
    }
    const gap = heard[i + 1].t - h.t;
    if (gap > before) earlyBefore++;
    if (gap > d.ms) {
      early++;
      lines.push({ t: h.t, kind: "fin trop tôt", text: `pause de ${gap} ms > attente ${d.ms} ms (${d.why}) — « ${h.text} »` });
    }
  });
  const end = heard.length ? speechEnd(heard[heard.length - 1].text, { final: true, tuning }).ms : 0;
  const endBefore = heard.length ? speechEndMs(heard[heard.length - 1].text) : 0;
  return { lines, early, earlyBefore, end, endBefore };
}

/** What the code of now decides on a recording. */
export function replay(rec: MicRecording, endTuning: EndTuning = DEFAULT_END_TUNING): Replay {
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
            if (cutsTutor(words, log.recent())) {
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
  // 3. SN4: the end of speech of each recognition
  const ends = { n: 0, ms: 0, before: 0, early: 0, earlyBefore: 0 };
  for (const id of recs) {
    const e = replayEnds(rec.heard.filter((h) => h.rec === id && h.text.trim()), endTuning);
    if (!e.lines.length && !e.end) continue;
    ends.n++;
    ends.ms += e.end;
    ends.before += e.endBefore;
    ends.early += e.early;
    ends.earlyBefore += e.earlyBefore;
    lines.push(...e.lines);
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
    ends: ends.n, endMs: ends.n ? Math.round(ends.ms / ends.n) : 0, endMsBefore: ends.n ? Math.round(ends.before / ends.n) : 0,
    early: ends.early, earlyBefore: ends.earlyBefore,
  };
}

/** The replay as text (the command prints it). */
export function replayText(rec: MicRecording, endTuning: EndTuning = DEFAULT_END_TUNING): string {
  const r = replay(rec, endTuning);
  const s = (ms: number) => `${(ms / 1000).toFixed(2).padStart(6)} s`;
  const head = [
    `Enregistrement du ${rec.startedAt}, ${(rec.durationMs / 1000).toFixed(1)} s, ${rec.levels.length} niveaux, ${rec.heard.length} transcriptions, ${rec.said.length} phrases de l'application.`,
    `Bruit de fond : ${r.noise.toFixed(4)} ; seuil au calme : ${r.quiet.toFixed(4)} ; niveau le plus fort pendant que l'application parle (son écho dans le micro) : ${r.peakTutor.toFixed(4)}.`,
    `Avec le code d'aujourd'hui : ${r.voices} voix détectées, ${r.echoes} échos écartés, ${r.cuts} coupures. À l'enregistrement : ${r.recordedCuts} coupures.`,
    `Fin de parole (attentes ${endTuning.doneMs} / ${endTuning.baseMs} / ${endTuning.openMs} ms : finie / neutre / ouverte) : ${r.ends} prises de parole, attente moyenne ${r.endMs} ms (avant SN4 : ${r.endMsBefore} ms) ; phrases coupées à une pause : ${r.early} (avant SN4 : ${r.earlyBefore}).`,
    "",
  ];
  return [...head, ...r.lines.map((l) => `${s(l.t)}  ${l.kind.padEnd(22)} ${l.text}`)].join("\n");
}
