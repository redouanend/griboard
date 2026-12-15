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
