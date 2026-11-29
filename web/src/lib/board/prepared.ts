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
  px: number;
  zone?: string;
  near?: { id: string; side: string; gap: number };
  center?: boolean; // laid out by an engine (table cell, tree node...)
  tilt?: [number, number]; // title: rotation and slant (degrees) about the box center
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
  folded: Box;
  unfolded: Box;
  title: { px: number; y: number; lines: Line[] } | null;
  px: number;
  lines: { y: number; lines: Line[] }[];
  sketch: [number, number] | null;
}
export interface AxesLayout extends Base {
  kind: "axes";
  px: number;
  tick: number;
  xticks_y: number;
  yticks_x: number;
  xticks: { at: number; label: string }[];
  yticks: { at: number; label: string }[];
  xlabel: [number, number] | null;
  ylabel: [number, number] | null;
}

export type ElLayout =
  | TextLayout
  | MathLayout
  | ListLayout
  | AskLayout
  | NoteLayout
  | AxesLayout;

export interface Layout {
  boards: { id: string; zones: Record<string, Box> }[];
  els: Record<string, ElLayout>;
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
