// Word timings of a spoken sentence (karaoke subtitle). Without voice they are estimated from
// the beat duration and the word lengths; the voice (S11) will give the real ones through the
// same interface (`WordTiming[]` per segment).

export interface WordTiming {
  word: string; // as written (punctuation kept)
  start: number; // seconds from the start of the beat, at 1x
  end: number;
}

/** Share of a voice-less beat taken by the speech (the rest: the pause before the next one). */
export const SPEECH_SHARE = 0.9;
const PAUSE_COMMA = 2; // extra weight after , ; :
const PAUSE_STOP = 4; // extra weight after . ! ? …

function weightOf(word: string): number {
  let w = word.length + 1;
  if (/[,;:]$/.test(word)) w += PAUSE_COMMA;
  else if (/[.!?…]$/.test(word)) w += PAUSE_STOP;
  return w;
}

/** Estimated timings: the words share `SPEECH_SHARE` of the beat in proportion to their
 * length, with a short extra pause after punctuation. */
export function estimateWordTimings(say: string, dur: number): WordTiming[] {
  const words = say.split(/\s+/).filter(Boolean);
  if (!words.length) return [];
  // a punctuation mark alone (« ! », « : ») sticks to the previous word
  const merged: string[] = [];
  for (const w of words) {
    if (merged.length && /^[!?;:»…]+$/.test(w)) merged[merged.length - 1] += ` ${w}`;
    else merged.push(w);
  }
  const weights = merged.map(weightOf);
  // the pause after the last word is not spoken
  const last = merged[merged.length - 1];
  weights[weights.length - 1] = last.length + 1;
  const total = weights.reduce((a, b) => a + b, 0);
  const speech = dur * SPEECH_SHARE;
  let t = 0;
  return merged.map((word, i) => {
    const start = t;
    t += (speech * weights[i]) / total;
    const end = start + ((speech * (word.length + 1)) / total);
    return { word, start, end: Math.min(end, t) };
  });
}

/** Number of words already said at `t` (seconds from the start of the beat, at 1x). */
export function saidCount(words: WordTiming[], t: number): number {
  let n = 0;
  while (n < words.length && words[n].start <= t) n++;
  return n;
}

/** End of the speech (last word), seconds from the start of the beat. */
export function speechEnd(words: WordTiming[]): number {
  return words.length ? words[words.length - 1].end : 0;
}

/** Cut the words into consecutive chunks no wider than `maxWidth` (one subtitle line each, or
 * two on a phone), of balanced widths (no last chunk of a single short word); a word wider than
 * the line is a chunk of its own. Returns the index of the first word of each chunk. */
export function chunkWords(words: string[], maxWidth: number, width: (s: string) => number): number[] {
  const greedy = fillChunks(words, maxWidth, width);
  if (greedy.length < 2) return greedy;
  // same number of chunks, each about as wide as the others
  const total = width(words.join(" "));
  for (const slack of [1.05, 1.15, 1.3]) {
    const target = Math.min(maxWidth, (total / greedy.length) * slack);
    const balanced = fillChunks(words, target, width);
    if (balanced.length === greedy.length) return balanced;
  }
  return greedy;
}

function fillChunks(words: string[], maxWidth: number, width: (s: string) => number): number[] {
  const starts: number[] = [];
  let line = "";
  words.forEach((w, i) => {
    const candidate = line ? `${line} ${w}` : w;
    if (!line || width(candidate) <= maxWidth) {
      if (!line) starts.push(i);
      line = candidate;
    } else {
      starts.push(i);
      line = w;
    }
  });
  return starts;
}

/** The chunk to show when `said` words are said: the one holding the word being said (the
 * last said word stays shown until the next one starts). */
export function chunkAt(starts: number[], said: number): number {
  const current = Math.max(0, said - 1);
  let k = 0;
  for (let j = 0; j < starts.length; j++) if (starts[j] <= current) k = j;
  return k;
}

/** Timings of a segment's sentence: given by the voice when there is one (S11), else estimated. */
export function wordTimingsOf(seg: { say: string; dur: number; words?: WordTiming[] }): WordTiming[] {
  return seg.words ?? estimateWordTimings(seg.say, seg.dur);
}
