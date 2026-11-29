/* Generated from api/app/scenario/scenario.schema.json by `npm run gen:types`. Do not edit. */

export interface Scenario {
  header: Header;
  /**
   * @minItems 1
   * @maxItems 20
   */
  steps: [Step, ...Step[]];
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Header".
 */
export interface Header {
  version: 1;
  lang: string;
  title: string;
  mode: "exercise" | "notion" | "exam";
  /**
   * @minItems 1
   * @maxItems 20
   */
  plan: [PlanItem, ...PlanItem[]];
  /**
   * @maxItems 12
   */
  vars?: Var[];
  /**
   * @maxItems 20
   */
  consts?: Const[];
  /**
   * @maxItems 20
   */
  defs?: Def[];
  /**
   * @maxItems 12
   */
  zones?: Zone[];
  /**
   * @maxItems 12
   */
  symbols?: Symbol[];
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "PlanItem".
 */
export interface PlanItem {
  id: string;
  title: string;
  kind: "explain" | "question";
  dur: number;
}
/**
 * Animated variable.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Var".
 */
export interface Var {
  name: string;
  unit?: string | null;
  init: number;
  min: number;
  max: number;
}
/**
 * Named constant of the problem (a = 1, b = -3...), usable in every expression.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Const".
 */
export interface Const {
  name: string;
  value: number;
  unit?: string | null;
}
/**
 * Named quantity computed from variables and earlier defs.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Def".
 */
export interface Def {
  name: string;
  expr: string;
  unit?: string | null;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Zone".
 */
export interface Zone {
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
}
/**
 * A symbol of the scenario: drawings in local coordinates (origin = its anchor point
 * for `use`), drawn once and reused, with named anchors.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Symbol".
 */
export interface Symbol {
  name: string;
  /**
   * @minItems 1
   * @maxItems 32
   */
  items: [
    (
      | Line
      | Arrow
      | Path
      | Circle
      | Ellipse
      | RectEl
      | Polygon
      | Dot
      | Axes
      | Curve
      | Brace
      | Dimension
      | Guide
      | Waves
      | Arc
      | Group
    ),
    ...(
      | Line
      | Arrow
      | Path
      | Circle
      | Ellipse
      | RectEl
      | Polygon
      | Dot
      | Axes
      | Curve
      | Brace
      | Dimension
      | Guide
      | Waves
      | Arc
      | Group
    )[]
  ];
  anchors?: {
    /**
     * @minItems 2
     * @maxItems 2
     *
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[a-z][a-z0-9_]{0,23}$".
     */
    [k: string]: [number, number];
  };
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Line".
 */
export interface Line {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  x1?: number | string;
  y1?: number | string;
  x2?: number | string;
  y2?: number | string;
  from?: string | null;
  to?: string | null;
  type: "line";
  id: string;
  on?: string | null;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Arrow".
 */
export interface Arrow {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  x1?: number | string;
  y1?: number | string;
  x2?: number | string;
  y2?: number | string;
  from?: string | null;
  to?: string | null;
  type: "arrow";
  id: string;
  head?: "end" | "both";
  style?: "plain" | "force";
  on?: string | null;
}
/**
 * SVG path data, restricted to commands and numbers.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Path".
 */
export interface Path {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  fill?: string | null;
  fill_opacity?: number;
  fill2?: string | null;
  hatch?: Hatch | null;
  type: "path";
  id: string;
  d: string;
}
/**
 * Hatched fill: parallel lines in the fill color (angle in degrees, gap in pixels).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Hatch".
 */
export interface Hatch {
  angle?: number;
  gap?: number;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Circle".
 */
export interface Circle {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  fill?: string | null;
  fill_opacity?: number;
  fill2?: string | null;
  hatch?: Hatch | null;
  type: "circle";
  id: string;
  cx: number | string;
  cy: number | string;
  r: number | string;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Ellipse".
 */
export interface Ellipse {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  fill?: string | null;
  fill_opacity?: number;
  fill2?: string | null;
  hatch?: Hatch | null;
  type: "ellipse";
  id: string;
  cx: number | string;
  cy: number | string;
  rx: number | string;
  ry: number | string;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "RectEl".
 */
export interface RectEl {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  fill?: string | null;
  fill_opacity?: number;
  fill2?: string | null;
  hatch?: Hatch | null;
  type: "rect";
  id: string;
  x: number | string;
  y: number | string;
  w: number | string;
  h: number | string;
  rx?: number;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Polygon".
 */
export interface Polygon {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  fill?: string | null;
  fill_opacity?: number;
  fill2?: string | null;
  hatch?: Hatch | null;
  type: "polygon";
  id: string;
  /**
   * @minItems 2
   * @maxItems 64
   */
  points: [
    [number | string, number | string],
    [number | string, number | string],
    ...[number | string, number | string][]
  ];
  closed?: boolean;
  on?: string | null;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Dot".
 */
export interface Dot {
  color?: string | null;
  role?: string | null;
  type: "point";
  id: string;
  x: number | string;
  y: number | string;
  r?: number;
  on?: string | null;
}
/**
 * Coordinate system: a box on the board and the data ranges it maps.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Axes".
 */
export interface Axes {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  type: "axes";
  id: string;
  x: number;
  y: number;
  w: number;
  h: number;
  /**
   * @minItems 2
   * @maxItems 2
   */
  xr: [number, number];
  /**
   * @minItems 2
   * @maxItems 2
   */
  yr: [number, number];
  xlabel?: string | null;
  ylabel?: string | null;
  ticks?: boolean;
  grid?: boolean;
}
/**
 * Function graph y = fn(var) or parametric (px(var), py(var)), in an axes.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Curve".
 */
export interface Curve {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  type: "curve";
  id: string;
  on: string;
  fn?: string | null;
  px?: string | null;
  py?: string | null;
  var?: string;
  /**
   * @minItems 2
   * @maxItems 2
   */
  domain: [number | string, number | string];
}
/**
 * Curly brace from (x1, y1) to (x2, y2), bulging to the left of the direction.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Brace".
 */
export interface Brace {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  type: "brace";
  id: string;
  x1: number | string;
  y1: number | string;
  x2: number | string;
  y2: number | string;
}
/**
 * Dimension line between two points: double arrows, offset sideways (extension lines).
 *
 * Its value is a text anchored to it (`near`), placed at its middle.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Dimension".
 */
export interface Dimension {
  color?: string | null;
  role?: string | null;
  x1?: number | string;
  y1?: number | string;
  x2?: number | string;
  y2?: number | string;
  from?: string | null;
  to?: string | null;
  type: "dimension";
  id: string;
  offset?: number;
  width?: number;
}
/**
 * Thin dotted recall line (water level -> point of a graph).
 *
 * It may touch the elements it links (`links`) without being an overlap.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Guide".
 */
export interface Guide {
  color?: string | null;
  role?: string | null;
  x1?: number | string;
  y1?: number | string;
  x2?: number | string;
  y2?: number | string;
  from?: string | null;
  to?: string | null;
  type: "guide";
  id: string;
  /**
   * @maxItems 4
   */
  links?: string[];
  width?: number;
}
/**
 * Rows of waves (water, river) from x to x + w, first row at y.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Waves".
 */
export interface Waves {
  color?: string | null;
  role?: string | null;
  type: "waves";
  id: string;
  x: number | string;
  y: number | string;
  w: number;
  rows?: number;
  amp?: number;
  length?: number;
  gap?: number;
  width?: number;
}
/**
 * Circular arc (moment, rotation) from angle `start` to `end` (degrees, clockwise on
 * screen from the x axis), with arrow heads.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Arc".
 */
export interface Arc {
  color?: string | null;
  role?: string | null;
  width?: number;
  dash?: boolean;
  type: "arc";
  id: string;
  cx: number | string;
  cy: number | string;
  r: number;
  start: number;
  end: number;
  head?: "none" | "end" | "both";
}
/**
 * Drawings moved together: translate (dx, dy), rotate (degrees) and scale about (ox, oy).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Group".
 */
export interface Group {
  type: "group";
  id: string;
  /**
   * @minItems 1
   * @maxItems 32
   */
  items: [
    (
      | Line
      | Arrow
      | Path
      | Circle
      | Ellipse
      | RectEl
      | Polygon
      | Dot
      | Axes
      | Curve
      | Brace
      | Dimension
      | Guide
      | Waves
      | Arc
      | Group
    ),
    ...(
      | Line
      | Arrow
      | Path
      | Circle
      | Ellipse
      | RectEl
      | Polygon
      | Dot
      | Axes
      | Curve
      | Brace
      | Dimension
      | Guide
      | Waves
      | Arc
      | Group
    )[]
  ];
  dx?: number | string;
  dy?: number | string;
  rotate?: number | string;
  scale?: number | string;
  ox?: number;
  oy?: number;
  anchors?: {
    /**
     * @minItems 2
     * @maxItems 2
     */
    [k: string]: [number | string, number | string];
  };
}
/**
 * A self-contained step: refers only to the header and to previous steps.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Step".
 */
export interface Step {
  id: string;
  kind: "explain" | "question";
  board?: NewBoard | null;
  /**
   * @minItems 1
   * @maxItems 20
   */
  beats: [Beat, ...Beat[]];
  question?: Question | null;
  /**
   * @maxItems 20
   */
  overlaps?: Overlap[];
}
/**
 * Open a new board at the start of the step; the previous one becomes a thumbnail.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "NewBoard".
 */
export interface NewBoard {
  id: string;
  /**
   * @maxItems 12
   */
  zones?: Zone[];
}
/**
 * One spoken sentence and what happens while it is said.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Beat".
 */
export interface Beat {
  say: string;
  /**
   * @maxItems 12
   */
  do?: (Draw | Erase | Highlight | PointAt | Animate | Clock | SetVar)[];
}
/**
 * Write or trace an element (fade: appear at once instead).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Draw".
 */
export interface Draw {
  do: "draw";
  el:
    | Text
    | Math
    | ListEl
    | Note
    | Line
    | Arrow
    | Path
    | Circle
    | Ellipse
    | RectEl
    | Polygon
    | Dot
    | Axes
    | Curve
    | Brace
    | Dimension
    | Guide
    | Waves
    | Arc
    | Group
    | Use;
  fade?: boolean;
}
/**
 * Handwritten text; inline LaTeX between $...$; {{expr}} shows a live value.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Text".
 */
export interface Text {
  color?: string | null;
  role?: string | null;
  /**
   * @maxItems 8
   */
  checks?: Check[];
  type: "text";
  id: string;
  text: string;
  at: InZone | Anchor;
  size?: "s" | "m" | "l" | "xl";
}
/**
 * A number written in a text is right: `expr` (variables, defs, consts) equals `value`.
 *
 * tol: absolute tolerance; none: half a unit of the last decimal of `value` (0.159 ->
 * 0.0005), exact (1e-9 relative) for an integer.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Check".
 */
export interface Check {
  expr: string;
  value: number;
  tol?: number | null;
}
/**
 * Stacked top to bottom by the code inside a named zone.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "InZone".
 */
export interface InZone {
  zone: string;
}
/**
 * Placed by the code next to another element.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Anchor".
 */
export interface Anchor {
  near: string;
  side?: "above" | "below" | "left" | "right";
  gap?: number;
}
/**
 * Display formula (MathJax).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Math".
 */
export interface Math {
  color?: string | null;
  role?: string | null;
  /**
   * @maxItems 8
   */
  checks?: Check[];
  type: "math";
  id: string;
  tex: string;
  at: InZone | Anchor;
  size?: "s" | "m" | "l" | "xl";
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "ListEl".
 */
export interface ListEl {
  color?: string | null;
  role?: string | null;
  /**
   * @maxItems 8
   */
  checks?: Check[];
  type: "list";
  id: string;
  /**
   * @minItems 1
   * @maxItems 8
   */
  items: [string, ...string[]];
  at: InZone | Anchor;
  ordered?: boolean;
  size?: "s" | "m" | "l" | "xl";
}
/**
 * Sticky note: folded in the reserved top-right corner (small tilted sheet, its title).
 *
 * When drawn, it is shown unfolded over the board during that beat, then folds back into
 * the corner (`open: false`: it appears folded at once). The student reopens it by a click.
 * The unfolded content is drawn over the board on demand: no overlap check.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Note".
 */
export interface Note {
  color?: string | null;
  role?: string | null;
  /**
   * @maxItems 8
   */
  checks?: Check[];
  type: "note";
  id: string;
  title?: string | null;
  /**
   * @maxItems 8
   */
  lines?: string[];
  /**
   * @maxItems 12
   */
  sketch?: (
    | Line
    | Arrow
    | Path
    | Circle
    | Ellipse
    | RectEl
    | Polygon
    | Dot
    | Axes
    | Curve
    | Brace
    | Dimension
    | Guide
    | Waves
    | Arc
    | Group
  )[];
  open?: boolean;
}
/**
 * A symbol placed on the board: `lib:<name>` (built-in library) or a `header.symbols`
 * name; moved to (x, y), scaled, rotated (degrees) about its origin.
 *
 * Expanded before validation into a group of drawings with the same id; its anchors become
 * usable as `"<id>.<anchor>"` in `from` / `to` of lines, arrows, guides and dimensions.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Use".
 */
export interface Use {
  type: "use";
  id: string;
  symbol: string;
  x: number | string;
  y: number | string;
  scale?: number;
  rotate?: number;
  flip?: boolean;
  color?: string | null;
  fill?: string | null;
  params?: {
    /**
     * This interface was referenced by `undefined`'s JSON-Schema definition
     * via the `patternProperty` "^[A-Za-z][A-Za-z0-9_]{0,15}$".
     */
    [k: string]: number | string;
  };
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Erase".
 */
export interface Erase {
  do: "erase";
  /**
   * @minItems 1
   * @maxItems 32
   */
  ids: [string, ...string[]];
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Highlight".
 */
export interface Highlight {
  do: "highlight";
  id: string;
  color?: string | null;
}
/**
 * Gribou points at an element.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "PointAt".
 */
export interface PointAt {
  do: "point";
  id: string;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Animate".
 */
export interface Animate {
  do: "animate";
  var: string;
  to: number;
  dur: number;
  ease?: "linear" | "smooth";
}
/**
 * Make a variable run at `rate` units per second until a bound (0 stops it).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Clock".
 */
export interface Clock {
  do: "clock";
  var: string;
  rate: number;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "SetVar".
 */
export interface SetVar {
  do: "set";
  var: string;
  value: number;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Question".
 */
export interface Question {
  ask: string;
  at: InZone | Anchor;
  answer: NumberAnswer | ExprAnswer | ChoiceAnswer | TextAnswer;
  choices?: [string, string, ...string[]] | null;
  /**
   * @minItems 1
   * @maxItems 2
   */
  hints: [string, ...string[]];
  /**
   * @minItems 1
   * @maxItems 8
   */
  solution: [Beat, ...Beat[]];
}
/**
 * Number; tol is absolute (none: 1 % relative); expr: how it is computed (checked).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "NumberAnswer".
 */
export interface NumberAnswer {
  type: "number";
  value: number;
  tol?: number | null;
  unit?: string | null;
  expr?: string | null;
}
/**
 * Expression compared symbolically (SymPy); free symbols allowed.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "ExprAnswer".
 */
export interface ExprAnswer {
  type: "expr";
  value: string;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "ChoiceAnswer".
 */
export interface ChoiceAnswer {
  type: "choice";
  index: number;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "TextAnswer".
 */
export interface TextAnswer {
  type: "text";
  /**
   * @minItems 1
   * @maxItems 5
   */
  criteria: [string, ...string[]];
}
/**
 * A wanted overlap between two elements (everything else must not overlap).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Overlap".
 */
export interface Overlap {
  /**
   * @minItems 2
   * @maxItems 2
   */
  ids: [string, string];
  why: string;
}
