// Light hand-drawn stroke: a deterministic wobble of polylines (seed = element id), small
// overshoots at the corners and a slightly varying width. Applied to strokes, outlines and
// axes, never to texts or formulas. The validator adds ROUGH_MARGIN to the ink of every
// stroke (api/app/scenario/shapes.py, ROUGH) so that its checks stay true.
export const ROUGH_MARGIN = 2;
export const MAX_AMPLITUDE = 1.5; // px, at intensity 1
const OVERSHOOT = 2; // px, at intensity 1 (within ROUGH_MARGIN)
const CORNER = (35 * Math.PI) / 180; // turn above which a vertex is a corner
const WAVE = 70; // px, length of one wobble
// L3: a run (a straight or smooth piece between two corners) shorter than this is drawn as is,
// without wobble nor overshoot: a "−", a small arrow head or a bar of a barcode stays straight
export const SHORT_RUN = 24; // px

type Pt = [number, number];

/** FNV-1a hash of a string: the seed of an element. */
export function seedOf(text: string): number {
  let h = 0x811c9dc5;
  for (let i = 0; i < text.length; i++) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 0x01000193);
  }
  return h >>> 0;
}

/** Small deterministic random generator (mulberry32). */
export function rng(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const f = (n: number) => (Math.round(n * 100) / 100).toString();

function splitAtCorners(pts: Pt[], closed: boolean): { run: Pt[]; startCorner: boolean; endCorner: boolean }[] {
  const n = pts.length;
  const isCorner = (i: number): boolean => {
    if (!closed && (i === 0 || i === n - 1)) return false;
    const a = pts[(i - 1 + n) % n], b = pts[i], c = pts[(i + 1) % n]; // prettier-ignore
    const t1 = Math.atan2(b[1] - a[1], b[0] - a[0]);
    const t2 = Math.atan2(c[1] - b[1], c[0] - b[0]);
    let d = Math.abs(t2 - t1);
    if (d > Math.PI) d = 2 * Math.PI - d;
    return d > CORNER;
  };
  const ring = closed ? [...pts, pts[0]] : pts;
  const runs: { run: Pt[]; startCorner: boolean; endCorner: boolean }[] = [];
  let cur: Pt[] = [ring[0]];
  let startCorner = closed && isCorner(0);
  for (let i = 1; i < ring.length; i++) {
    cur.push(ring[i]);
    const idx = i % n;
    const last = i === ring.length - 1;
    if (!last && isCorner(idx)) {
      runs.push({ run: cur, startCorner, endCorner: true });
      cur = [ring[i]];
      startCorner = true;
    } else if (last) {
      runs.push({ run: cur, startCorner, endCorner: closed && isCorner(0) });
    }
  }
  return runs;
}

/** Wobbled path data of a polyline; `intensity` 0 returns the plain polyline. */
export function roughD(pts: Pt[], closed: boolean, seed: number, intensity: number): string {
  if (pts.length < 2) return "";
  if (intensity <= 0) return pts.map((p, i) => `${i ? "L" : "M"}${f(p[0])} ${f(p[1])}`).join("") + (closed ? "Z" : "");
  const rand = rng(seed);
  const amp = MAX_AMPLITUDE * Math.min(1, intensity);
  const over = OVERSHOOT * Math.min(1, intensity);
  const out: string[] = [];
  const runs = splitAtCorners(pts, closed);
  // a smooth closed loop without corners overlaps its start a little
  if (closed && runs.length === 1 && !runs[0].startCorner) runs[0].endCorner = true;
  for (const { run, startCorner, endCorner } of runs) {
    // resample along the run, then offset each sample by a smooth noise along the normal
    let total = 0;
    const lens = [0];
    for (let i = 1; i < run.length; i++) {
      total += Math.hypot(run[i][0] - run[i - 1][0], run[i][1] - run[i - 1][1]);
      lens.push(total);
    }
    if (total < 1e-6) continue;
    if (total < SHORT_RUN) {
      // draw the same random numbers as a long run: the runs after it keep their wobble
      rand();
      rand();
      if (startCorner) rand();
      if (endCorner) rand();
      out.push(run.map((p, i) => `${i ? "L" : "M"}${f(p[0])} ${f(p[1])}`).join(""));
      continue;
    }
    const phase = rand() * Math.PI * 2;
    const phase2 = rand() * Math.PI * 2;
    const k = (2 * Math.PI) / WAVE;
    // one sample every 12 px, but never fewer than the vertices of the run: a small circle
    // (48 vertices) stays round instead of becoming a polygon of 7 or 8 sides
    const samples = Math.max(2, Math.ceil(total / 12), run.length - 1);
    const pointAt = (s: number): { p: Pt; t: Pt } => {
      let j = 1;
      while (j < lens.length - 1 && lens[j] < s) j++;
      const a = run[j - 1], b = run[j]; // prettier-ignore
      const seg = lens[j] - lens[j - 1] || 1;
      const u = Math.min(1, Math.max(0, (s - lens[j - 1]) / seg));
      const tx = (b[0] - a[0]) / seg, ty = (b[1] - a[1]) / seg; // prettier-ignore
      return { p: [a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u], t: [tx, ty] };
    };
    const pts2: Pt[] = [];
    const ends = Math.min(total / 4, 20); // the wobble fades out at both ends of a run
    for (let i = 0; i <= samples; i++) {
      const s = (total * i) / samples;
      const { p, t } = pointAt(s);
      const fade = Math.min(1, s / ends, (total - s) / ends);
      const off = amp * fade * (0.65 * Math.sin(k * s + phase) + 0.35 * Math.sin(2.3 * k * s + phase2));
      pts2.push([p[0] - t[1] * off, p[1] + t[0] * off]);
    }
    // overshoot past the corners, along the run's direction
    if (startCorner) {
      const { t } = pointAt(0);
      const o = over * (0.5 + rand() * 0.5);
      pts2[0] = [pts2[0][0] - t[0] * o, pts2[0][1] - t[1] * o];
    }
    if (endCorner) {
      const { t } = pointAt(total);
      const o = over * (0.5 + rand() * 0.5);
      const l = pts2.length - 1;
      pts2[l] = [pts2[l][0] + t[0] * o, pts2[l][1] + t[1] * o];
    }
    out.push(pts2.map((p, i) => `${i ? "L" : "M"}${f(p[0])} ${f(p[1])}`).join(""));
  }
  return out.join("");
}

/** Stroke width varied a little (±12 % at intensity 1), the same at every reading. */
export function roughWidth(width: number, seed: number, intensity: number): number {
  if (intensity <= 0) return width;
  return width * (1 + 0.12 * Math.min(1, intensity) * (rng(seed ^ 0x9e3779b9)() * 2 - 1));
}

/** Largest distance between a polyline and its wobbled version (tests). */
export function maxDeviation(pts: Pt[], d: string): number {
  const got = [...d.matchAll(/[ML](-?[\d.]+) (-?[\d.]+)/g)].map((m) => [Number(m[1]), Number(m[2])] as Pt);
  let worst = 0;
  for (const p of got) {
    let best = Infinity;
    for (let i = 1; i < pts.length; i++) best = Math.min(best, segDist(p, pts[i - 1], pts[i]));
    if (pts.length === 1) best = Math.hypot(p[0] - pts[0][0], p[1] - pts[0][1]);
    worst = Math.max(worst, best);
  }
  return worst;
}

function segDist(p: Pt, a: Pt, b: Pt): number {
  const dx = b[0] - a[0], dy = b[1] - a[1]; // prettier-ignore
  const l2 = dx * dx + dy * dy || 1;
  const u = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2));
  return Math.hypot(p[0] - a[0] - u * dx, p[1] - a[1] - u * dy);
}
