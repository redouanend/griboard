// M5 (trial run by Claude on 15/12, point 11): when the camera zooms on a figure (`zoom` view
// of the API), the text column on the left was cut at the edge of the screen. The view keeps the
// text blocks of the same step when they fit on the screen with the figure (never closer than
// the API's view); otherwise it frames the figure without cutting a block in the middle.
import type { Block, Box } from "./prepared";
import type { Segment } from "./timing";

const VIEW_W = 1600;
const VIEW_H = 900;
export const SUBTITLE_H = 72; // the subtitle band keeps its size on screen (API: SUBTITLE_BAND)
const PAD = 24; // room around what the view must show
const CLEAR = 8; // room between a block left out and the edge of the view

type Beam = Pick<Segment, "stepId" | "acts">;

const union = (boxes: Box[]): Box => {
  const x0 = Math.min(...boxes.map((b) => b[0]));
  const y0 = Math.min(...boxes.map((b) => b[1]));
  const x1 = Math.max(...boxes.map((b) => b[0] + b[2]));
  const y1 = Math.max(...boxes.map((b) => b[1] + b[3]));
  return [x0, y0, x1 - x0, y1 - y0];
};

/** The text blocks the step of segment `i` has written so far (in the text column). */
export function stepTexts(lesson: Beam[], i: number, blocks: readonly Block[]): Box[] {
  const ids = new Set<string>();
  const step = lesson[i]?.stepId;
  for (let j = 0; j <= i; j++) {
    if (lesson[j].stepId !== step) continue;
    for (const { act } of lesson[j].acts) {
      const el = (act as { el?: { id?: string; in?: string | null } }).el;
      if (act.do === "draw" && el?.id && !el.in) ids.add(el.id);
    }
  }
  return blocks.filter((b) => b.kind === "text" && ids.has(b.id)).map((b) => b.box);
}

/** A 16:9 view showing `what` whole above the subtitle band, at most as close as `view`; null
 * when it needs a wider view than the page. */
function fitting(what: Box, view: Box): Box | null {
  const room = VIEW_H - SUBTITLE_H;
  const s = Math.min(VIEW_W / view[2], VIEW_W / (what[2] + 2 * PAD), room / (what[3] + 2 * PAD));
  if (s < 1) return null;
  const w = VIEW_W / s;
  const x = Math.max(0, Math.min(VIEW_W - w, what[0] + what[2] / 2 - w / 2));
  const y = Math.max(0, what[1] + what[3] / 2 - room / s / 2);
  return [x, y, w, VIEW_H / s];
}

const cuts = (v: Box, b: Box): "left" | "right" | null => {
  if (b[1] + b[3] <= v[1] || b[1] >= v[1] + v[3]) return null; // above or below the view
  if (b[0] < v[0] && b[0] + b[2] > v[0]) return "left";
  if (b[0] < v[0] + v[2] && b[0] + b[2] > v[0] + v[2]) return "right";
  return null;
};

/** The view moved sideways so that no block is cut at its edges, the figure `focus` kept whole;
 * unchanged when it cannot be. */
export function uncut(view: Box, focus: Box, blocks: Box[]): Box {
  let v: Box = view;
  for (let round = 0; round < 4; round++) {
    const cut = blocks.map((b) => [b, cuts(v, b)] as const).find(([, c]) => c);
    if (!cut) return v;
    const [b, side] = cut;
    const w = v[2];
    // a block cut at the left: the view starts after it, or before it (then it is whole)
    const tries = side === "left" ? [b[0] + b[2] + CLEAR, b[0] - CLEAR] : [b[0] - CLEAR - w, b[0] + b[2] + CLEAR - w];
    const next = tries
      .map((x) => [x, v[1], w, v[3]] as Box)
      .find((c) => c[0] >= 0 && c[0] <= focus[0] && c[0] + w >= focus[0] + focus[2] && !cuts(c, b));
    if (!next) return view;
    v = next;
  }
  return blocks.some((b) => cuts(v, b)) ? view : v;
}

/** M5: the view of a beat zoomed on a figure, with the text of its step when it fits. */
export function keepText(view: Box, focus: Box, texts: Box[], blocks: readonly Block[]): Box {
  const written = blocks.filter((b) => b.kind === "text" || b.kind === "note").map((b) => b.box);
  for (const keep of [texts, texts.slice(-1)]) {
    if (!keep.length) continue;
    const v = fitting(union([focus, ...keep]), view);
    if (v) return uncut(v, union([focus, ...keep]), written);
  }
  return uncut(view, focus, written);
}

// --- MOB1: the notebook on a phone held upright -------------------------------------------------

/** MOB1: narrowest view width (notebook px) on a narrow screen: the text of the notebook stays
 * readable (≈ 17 px on a 390 px wide phone) without cutting a block too often. */
export const NARROW_MIN_W = 700;

/** MOB1: what segment `i` writes (its blocks, a drawing inside a figure counts as the figure)
 * and the text its step wrote so far, as boxes of the notebook. */
export function beatBoxes(lesson: Beam[], i: number, blocks: readonly Block[]): Box[] {
  const ids = new Set<string>();
  for (const { act } of lesson[i]?.acts ?? []) {
    const el = (act as { el?: { id?: string; in?: string | null } }).el;
    const id = el?.in || el?.id;
    if (id) ids.add(id);
  }
  return [...blocks.filter((b) => ids.has(b.id)).map((b) => b.box), ...stepTexts(lesson, i, blocks)];
}

/** MOB1: the API's view `view` (made for a 16:9 screen) narrowed for a screen of proportions
 * `aspect` (width / height) narrower than it: the width shows what the beat writes (`what`,
 * the boxes in the view's height), at least NARROW_MIN_W, never wider than the view; the
 * height stays (more notebook shows below). Unchanged on a wide screen. */
export function narrowView(view: Box, what: readonly Box[], aspect: number): Box {
  const [x, y, w, h] = view;
  if (aspect >= 1 || w <= NARROW_MIN_W) return view;
  const seen = what.filter((b) => b[1] < y + h && b[1] + b[3] > y && b[0] < x + w && b[0] + b[2] > x);
  let x0 = x;
  let x1 = x + w;
  if (seen.length) {
    x0 = Math.max(x, Math.min(...seen.map((b) => b[0])) - PAD);
    x1 = Math.min(x + w, Math.max(...seen.map((b) => b[0] + b[2])) + PAD);
  } else {
    x1 = x + NARROW_MIN_W; // nothing written yet: the start of the lines
  }
  if (x1 - x0 < NARROW_MIN_W) {
    const grow = NARROW_MIN_W - (x1 - x0);
    x0 = Math.max(x, x0 - grow / 2);
    x1 = Math.min(x + w, x0 + NARROW_MIN_W);
    x0 = Math.max(x, x1 - NARROW_MIN_W);
  }
  return [x0, y, x1 - x0, h];
}

/** MOB2: narrowest view width (notebook px) on the « Au programme » on a narrow screen: its
 * lines stay readable (≈ 15 px on a 393 px wide phone, the margin card is narrow). */
export const PLAN_MIN_W = 480;

/** MOB2 (iPhone of 19/12: the whole board, tiny, while waiting on the programme): on a screen
 * narrower than the view (`aspect` < 1), the view of the « Au programme » narrowed on its card
 * (`card`, a box of the notebook), whatever the view's height (also while the camera glides to
 * it): at least `minW` wide, centred on the card, inside the view's width. */
export function planNarrow(view: Box, card: Box, aspect: number, minW = PLAN_MIN_W): Box {
  const [x, y, w, h] = view;
  if (aspect >= 1 || w <= minW) return view;
  let x0 = Math.max(x, card[0] - PAD);
  let x1 = Math.min(x + w, card[0] + card[2] + PAD);
  if (x1 - x0 < minW) {
    const mid = (x0 + x1) / 2;
    x0 = Math.max(x, Math.min(mid - minW / 2, x + w - minW));
    x1 = x0 + minW;
  }
  return [x0, y, x1 - x0, h];
}

// the share of a view the API keeps free above and below its text (camera.ts ROOM_TOP /
// ROOM_BOTTOM, not imported: camera.ts imports this module)
const ROOM_T = 24 / VIEW_H;
const ROOM_B = 96 / VIEW_H;

/** MOB2 (iPhone of 19/12, landscape: the board small in the middle, empty sides): on a screen
 * wider than the view's text (a phone held sideways), the view shows what the beat writes
 * (`what`) as big as the screen allows: the page's width when it fits in the screen's height
 * (centred on it), else just its height (the paper goes on at the sides). Unchanged when the
 * screen is not wider than the view's text, or when nothing is written. */
export function shortView(view: Box, what: readonly Box[], aspect: number): Box {
  const [x, y, w, h] = view;
  const top0 = y + h * ROOM_T;
  const bottom0 = y + h * (1 - ROOM_B);
  if (aspect <= w / (bottom0 - top0)) return view;
  // what the view itself shows (at least half of it): a block elsewhere is not followed
  const seen = what.filter((b) => Math.min(b[1] + b[3], bottom0) - Math.max(b[1], top0) >= b[3] / 2);
  if (!seen.length) return view;
  const lo = Math.max(top0, Math.min(...seen.map((b) => b[1])) - PAD);
  const hi = Math.min(bottom0, Math.max(...seen.map((b) => b[1] + b[3])) + PAD);
  const shown = w / aspect; // the text height shown at the view's width
  if (hi - lo > shown) return view; // too tall: the view of the API, nothing cut
  const top = Math.min(Math.max(top0, (lo + hi) / 2 - shown / 2), bottom0 - shown);
  const h2 = shown / (1 - ROOM_T - ROOM_B);
  return [x, top - h2 * ROOM_T, w, h2];
}

/** MOB2: the view of the beat on a phone (`aspect`: width / height of the part of the screen no
 * control covers). `own`: the blocks the beat itself writes; `texts`: the text its step wrote so
 * far. Upright: narrowed on what the beat writes, with its step's text when both fit (MOB1),
 * or on the « Au programme » card when the camera is on it (`onPlan`: waiting on it, its
 * passage, the end); sideways (`sideways`): what the beat writes, as big as it fits. */
export function phoneView(view: Box, own: readonly Box[], texts: readonly Box[], card: Box | null, onPlan: boolean, aspect: number, sideways = false): Box {
  if (onPlan) return aspect < 1 && card ? planNarrow(view, card, aspect) : view;
  if (aspect < 1) {
    const both = [...own, ...texts];
    const what = !own.length ? texts : both.length && union(both)[2] <= NARROW_MIN_W - 2 * PAD ? both : own;
    return narrowView(view, what, aspect);
  }
  if (sideways) return shortView(view, own.length ? own : texts.slice(-1), aspect);
  return view;
}

/** MOB2: the blocks segment `i` itself writes (a drawing inside a figure counts as the figure).
 * With `t` (s into the segment): only the block of the pen at that moment (the last act begun
 * that draws), so that a phone follows the pen from the text to the figure. */
export function ownBoxes(lesson: Beam[], i: number, blocks: readonly Block[], t?: number): Box[] {
  const acts = lesson[i]?.acts ?? [];
  if (t !== undefined) {
    for (let k = acts.length - 1; k >= 0; k--) {
      if (acts[k].t0 > t) continue;
      const one = beatBoxes([{ stepId: "\u0000", acts: [acts[k]] }], 0, blocks);
      if (one.length) return one;
    }
  }
  return beatBoxes([{ stepId: "\u0000", acts }], 0, blocks);
}

type Glide = { step: string; beat: string; x: number; y: number; scale?: number };

/** MOB2: the blocks of the notebook where they are at segment `i`: a figure that glides down the
 * notebook (`glides` of its layout) has its last glide played so far, not its final place (the
 * camera of a phone frames what is really there). `els`: the layout's elements. */
export function blocksAt(blocks: readonly Block[], els: Record<string, unknown>, lesson: Pick<Segment, "stepId" | "index">[], i: number): Block[] {
  return blocks.map((b) => {
    const glides = (els[b.id] as { glides?: Glide[]; box?: Box } | undefined)?.glides;
    const first = (els[b.id] as { box?: Box } | undefined)?.box;
    if (!glides?.length || !first) return b;
    let box: Box = first;
    for (const g of glides) {
      const at = lesson.findIndex((s) => s.stepId === g.step && `beats[${s.index}]` === g.beat);
      if (at < 0 || at > i) break;
      const s = g.scale ?? 1;
      box = [g.x, g.y, first[2] * s, first[3] * s];
    }
    return { ...b, box };
  });
}
