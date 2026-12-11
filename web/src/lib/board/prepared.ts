// Response of POST /scenario/preparer: the validator's report, the fixed scenario and the
// resolved layout (api/app/scenario/resolve.py). The player only draws what is given here.
import type { Scenario } from "@/lib/scenario/types";

export type Box = [number, number, number, number]; // x, y, w, h (virtual pixels)

export interface Line {
  text: string; // original words, {{expr}} kept
  y: number; // offset from the first line
  h: number;
  w: number; // width with the widest live values (widest font)
}

interface Base {
  board: number;
  step: string;
  beat: string;
}

interface Placed extends Base {
  box: Box;
  block?: "text" | "section"; // cahier: laid out by the code in the text column (or across)
  section?: string; // a section title: the step of the plan it opens
  in?: string; // cahier: the figure it is drawn in (notebook coordinates for texts)
  px: number;
  zone?: string;
  near?: { id: string; side: string; gap: number };
  center?: boolean; // laid out by an engine (table cell, tree node...)
  tilt?: [number, number]; // title: rotation and slant (degrees) about the box center
  bold?: boolean; // S08g: the whole text in bold (a section title, `"bold": true`)
  aside?: Box; // S08i: an aside block, the card around it in the right-hand column
}

export interface TextLayout extends Placed {
  kind: "text";
  lines: Line[];
}
export interface MathLayout extends Placed {
  kind: "math";
  tex: { w: number; h: number };
}
export interface ListLayout extends Placed {
  kind: "list";
  indent: number;
  items: { mark: string; y: number; lines: Line[] }[];
}
export interface AskLayout extends Placed {
  kind: "ask";
  label: { text: string; x: number; y: number; px: number; h: number };
  ask: { x: number; y: number; lines: Line[] };
  chips: { index: number; x: number; y: number; w: number; h: number; lines: Line[] }[];
}
export interface NoteLayout extends Base {
  kind: "note";
  block?: "note"; // cahier: laid out in the figures column, never folded (folded = unfolded)
  folded: Box;
  unfolded: Box;
  title: { px: number; y: number; lines: Line[] } | null;
  px: number;
  lines: { y: number; lines: Line[] }[];
  sketch: [number, number] | null;
}
export interface AxesLayout extends Base {
  kind: "axes";
  in?: string; // cahier: local frame of this figure
  px: number;
  tick: number;
  xticks_y: number;
  yticks_x: number;
  xticks: { at: number; label: string }[];
  yticks: { at: number; label: string }[];
  xlabel: [number, number] | null;
  ylabel: [number, number] | null;
}

export interface FigureLayout extends Base {
  kind: "figure";
  box: Box; // on the notebook; its drawings keep the local frame (translated by box x, y)
  /** S08o: where the local origin is when it moved in the figure (drawings out at the left or
   * the top): its drawings and their marks are translated by it instead of box x, y. */
  origin?: [number, number];
  large: boolean | "plein"; // S08n: figures + marge (true) or the whole width ("plein")
  with: string | null;
  /** S08f: it glides down next to the text it evolves with (never up); S08f2: or into a row,
   * reduced by `scale` (its local frame scaled, nothing redrawn). `final`, `scale`: its last
   * place and reduction. */
  glides?: { step: string; beat: string; x: number; y: number; scale: number }[];
  final?: Box;
  scale?: number;
}

export type ElLayout =
  | FigureLayout
  | TextLayout
  | MathLayout
  | ListLayout
  | AskLayout
  | NoteLayout
  | AxesLayout;

/** Camera of a beat (cahier): the block in focus and the 16:9 view that shows it. */
export interface CameraBeat {
  step: string;
  beat: string; // "beats[n]", "question", "solution[n]"
  focus: Box;
  view: Box; // 1600 x 900, smaller (zoom on a figure) or larger (a text with its figures)
  zoom?: boolean;
  overview?: Box; // S08f: last beat of a section, the step back over it shown at its end
  look?: Box; // S08f2: a view of a far figure shown first, before going down to write
  block?: string; // S08f: the block written at this beat (the last one)
  figures?: string[]; // S08f2: the figures whole in the view (looked at, or evolving with the text)
}

export interface Block {
  id: string;
  kind: "text" | "section" | "figure" | "ask" | "note";
  box: Box;
}

/** S13m: an annex page: a mini-step (`q1`) on a page of its own, its title from the plan. */
export interface Annex {
  step: string;
  title: string;
  box: Box;
  steps?: string[]; // R18: every mini-step written on this page (the first one included)
}

export interface Cahier {
  height: number;
  width?: number; // A2: the board's width, its answer zones right of the notebook included
  // S08n: three zones (`text` = calculs, `figures`, `marge`); `wide` = figures + marge
  columns: { text: [number, number]; figures: [number, number]; marge?: [number, number]; wide?: [number, number]; full: [number, number] };
  camera: CameraBeat[];
  annexes?: Annex[]; // S13m: the annex pages (a mini-step of an intervention on a page of its own)
  blocks: Block[];
  // T4: the four named zones ([x, y, w, h]: `fil`, `visuel`, `programme`, `aparte`) of a new
  // lesson, and the blank zones opened when a step no longer fitted its screen
  zones?: Record<"fil" | "visuel" | "programme" | "aparte", Box>;
  vierges?: { step: string; y: number }[];
}

/** A felt-pen mark (S08g), keyed by `"<do>|<id>|<text>|<nth>"`: one piece per written line of a
 * text (or the ink box of a drawing, a part, a formula), in the local frame of its figure when
 * `in`. `spans`: the plain characters of each line it covers, for the player to measure them
 * again in the chosen font. */
export interface MarkLayout {
  kind: "circle" | "underline" | "mark" | "box" | "tick" | "cross";
  pieces: Box[];
  in?: string;
  spans?: { item: number; line: number; from: number; to: number }[];
}

export interface Layout {
  boards: { id: string; zones: Record<string, Box> }[];
  els: Record<string, ElLayout>;
  marks?: Record<string, MarkLayout>;
  cahier?: Cahier;
}

export interface Metrics {
  line: number; // line height in em (tallest font)
  fonts: Record<string, { ascent: number; descent: number }>;
}

export interface ReportItem {
  type?: string;
  step?: string;
  beat?: string;
  ids?: string[];
  id?: string;
  msg: string;
  suggest?: string;
}

export interface Prepared {
  ok: boolean;
  fixes: ReportItem[];
  errors: ReportItem[];
  scenario?: Scenario;
  dark: Record<string, { color?: string; fill?: string }>;
  layout: Layout | null;
  metrics: Metrics;
}
