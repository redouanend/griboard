/* Generated from api/app/scenario/scenario.schema.json by `npm run gen:types`. Do not edit. */

export interface Scenario {
  header: Header;
  /**
   * @minItems 1
   * @maxItems 48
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
  layout?: "pages" | "cahier";
  title: string;
  mode: "exercise" | "notion" | "exam";
  length?: ("court" | "moyen" | "long") | null;
  niveau?: ("college" | "lycee" | "prepa_bts_but" | "licence" | "master") | null;
  /**
   * @maxItems 8
   */
  objectifs?: string[];
  /**
   * @maxItems 3
   */
  notions_cles?: string[];
  schema_situation?: boolean;
  /**
   * @minItems 1
   * @maxItems 48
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
  genre?: ("predire" | "calcul" | "qcm" | "completer" | "methode") | null;
  objet?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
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
  of?: string | null;
  in?: string | null;
  sym?: string | null;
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
   * @maxItems 40
   */
  overlaps?: Overlap[];
  word?: NewWord | null;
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
   * @maxItems 400
   */
  do?: (
    | Draw
    | Reveal
    | Erase
    | Highlight
    | PointAt
    | Animate
    | Clock
    | SetVar
    | Section
    | Strike
    | Mark
    | Annotate
  )[];
}
/**
 * Write or trace an element (fade: appear at once instead).
 *
 * parts: for an engine, the parts drawn now (all by default); the others come with
 * `reveal` later in the same step.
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
    | Use
    | Table
    | Tree
    | Flow
    | Timeline
    | Crowd
    | IconArray
    | Figure;
  fade?: boolean;
  parts?: string[] | null;
}
/**
 * Handwritten text; inline LaTeX between $...$; {{expr}} shows a live value; **...** writes
 * a few words in bold; `bold` writes the whole text in bold.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Text".
 */
export interface Text {
  color?: string | null;
  role?: string | null;
  of?: string | null;
  in?: string | null;
  /**
   * @maxItems 8
   */
  checks?: Check[];
  type: "text";
  id: string;
  text: string;
  at?: InZone | Anchor | Center | null;
  size?: "s" | "m" | "l" | "xl";
  bold?: boolean;
  aside?: boolean;
  zone?: ("fil" | "visuel" | "aparte") | null;
  points_to?: string | null;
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
 * Placed by the code next to another element, an engine part or a symbol anchor point
 * (`"camion.cabine"`).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Anchor".
 */
export interface Anchor {
  near: string;
  side?: "above" | "below" | "left" | "right";
  gap?: number;
  box?: [number, number, number, number] | null;
}
/**
 * Centered on a point: produced by the engines (cells, nodes, labels), not written.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Center".
 */
export interface Center {
  /**
   * @minItems 2
   * @maxItems 2
   */
  center: [number, number];
  w?: number;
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
  of?: string | null;
  in?: string | null;
  /**
   * @maxItems 8
   */
  checks?: Check[];
  type: "math";
  id: string;
  tex: string;
  at?: InZone | Anchor | Center | null;
  size?: "s" | "m" | "l" | "xl";
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "ListEl".
 */
export interface ListEl {
  color?: string | null;
  role?: string | null;
  of?: string | null;
  in?: string | null;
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
  at?: InZone | Anchor | Center | null;
  ordered?: boolean;
  size?: "s" | "m" | "l" | "xl";
  bold?: boolean;
  aside?: boolean;
  zone?: ("fil" | "visuel" | "aparte") | null;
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
  of?: string | null;
  in?: string | null;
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
  in?: string | null;
}
/**
 * Table. Parts: rows `r0` (header), `r1`..., cells `r<i>c<j>` (column 0 = labels).
 *
 * - variation: `xs` (values of x), `signs` = [the f' row], `var` = the f row; arrows are
 *   drawn from the sign of f'.
 * - sign: `xs`, `signs` = factor rows then the product row (checked: product of the signs).
 * - grid: `head` (corner then column headers) and `rows`; `total`: Total row and column
 *   computed by the code (numbers only).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Table".
 */
export interface Table {
  color?: string | null;
  role?: string | null;
  of?: string | null;
  in?: string | null;
  id: string;
  x: number;
  y: number;
  size?: "s" | "m";
  type: "table";
  kind: "variation" | "sign" | "grid";
  xlabel?: string;
  /**
   * @maxItems 12
   */
  xs?: string[];
  /**
   * @maxItems 6
   */
  signs?: SignRow[];
  var?: VariationRow | null;
  /**
   * @maxItems 9
   */
  head?: (string | "")[];
  /**
   * @maxItems 8
   */
  rows?: GridRow[];
  total?: boolean;
}
/**
 * A sign row: one mark per slot, slots = points and intervals between them (2n - 1).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "SignRow".
 */
export interface SignRow {
  label: string;
  /**
   * @minItems 1
   * @maxItems 23
   */
  signs: ["+" | "-" | "0" | "||" | "", ...("+" | "-" | "0" | "||" | "")[]];
}
/**
 * The row of f: a value per x ("" none, "||" forbidden value, "a||b" limits on each
 * side); `trend` (up / down per interval) is optional and must agree with the sign row.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "VariationRow".
 */
export interface VariationRow {
  label: string;
  /**
   * @minItems 2
   * @maxItems 12
   */
  values: [string | "", string | "", ...(string | "")[]];
  trend?: ("up" | "down")[] | null;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "GridRow".
 */
export interface GridRow {
  label: string;
  /**
   * @minItems 1
   * @maxItems 8
   */
  cells: [string, ...string[]];
}
/**
 * Nodes and edges laid out by the code. Parts: each node id (node, edge from its
 * parent, its label), `e_<a>_<b>` for a graph edge, `l<k>` for a network layer.
 *
 * - probability: weighted tree (sum of the `p` of the children of a node = 1, checked);
 * - hierarchy: org chart, decision or search tree;
 * - graph: vertices on a circle (deterministic), `edges`, `directed`;
 * - network: `layers` (neurons per layer), full connections.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Tree".
 */
export interface Tree {
  color?: string | null;
  role?: string | null;
  of?: string | null;
  in?: string | null;
  id: string;
  x: number;
  y: number;
  size?: "s" | "m";
  type: "tree";
  kind: "probability" | "hierarchy" | "graph" | "network";
  dir?: "right" | "down";
  /**
   * @maxItems 31
   */
  nodes?: TreeNode[];
  /**
   * @maxItems 30
   */
  edges?: TreeEdge[];
  directed?: boolean;
  /**
   * @maxItems 6
   */
  layers?: number[];
  /**
   * @maxItems 6
   */
  layer_labels?: string[];
  gap?: number;
}
/**
 * A node: a text (inline LaTeX allowed) or a symbol; `p`: label of the edge from its
 * parent (a probability in a probability tree); `result`: text at the end of a leaf.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "TreeNode".
 */
export interface TreeNode {
  id: string;
  parent?: string | null;
  label?: string | null;
  symbol?: string | null;
  p?: string | null;
  result?: string | null;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "TreeEdge".
 */
export interface TreeEdge {
  a: string;
  b: string;
  label?: string | null;
}
/**
 * Boxes and labelled arrows. Parts: each box id, `a<k>` for the k-th arrow.
 *
 * Layout: in layers along `dir` from the arrows, or the grid given by `row` / `col`.
 * Presets: `actantiel` (box ids destinateur, objet, destinataire, adjuvant, sujet,
 * opposant; arrows added), `pyramide` (boxes = floors from the top).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Flow".
 */
export interface Flow {
  color?: string | null;
  role?: string | null;
  of?: string | null;
  in?: string | null;
  id: string;
  x: number;
  y: number;
  size?: "s" | "m";
  type: "flow";
  dir?: "down" | "right";
  preset?: ("actantiel" | "pyramide") | null;
  /**
   * @minItems 1
   * @maxItems 16
   */
  boxes: [FlowBox, ...FlowBox[]];
  /**
   * @maxItems 24
   */
  arrows?: FlowArrow[];
  box_w?: number;
  gap?: number;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "FlowBox".
 */
export interface FlowBox {
  id: string;
  text: string;
  shape?: "rect" | "round" | "diamond" | "oval" | "parallelogram";
  row?: number | null;
  col?: number | null;
  fill?: string | null;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "FlowArrow".
 */
export interface FlowArrow {
  a: string;
  b: string;
  label?: string | null;
  dash?: boolean;
}
/**
 * Time axis at a fixed scale, registers stacked above it. Parts: `axis`, `reg<k>`
 * (register label), each event / period / span id.
 *
 * `breaks`: spans cut out of the axis (drawn as a zigzag); every date must be on the axis.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Timeline".
 */
export interface Timeline {
  color?: string | null;
  role?: string | null;
  of?: string | null;
  in?: string | null;
  id: string;
  x: number;
  y: number;
  size?: "s" | "m";
  type: "timeline";
  w?: number;
  start: number;
  end: number;
  step: number;
  unit?: "year" | "century" | "step";
  /**
   * @maxItems 4
   */
  registers?: TimelineRegister[];
  /**
   * @maxItems 16
   */
  events?: TimelineEvent[];
  /**
   * @maxItems 12
   */
  periods?: TimelinePeriod[];
  /**
   * @maxItems 6
   */
  spans?: TimelineSpan[];
  /**
   * @maxItems 2
   */
  breaks?: [number, number][];
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "TimelineRegister".
 */
export interface TimelineRegister {
  label: string;
  color?: string | null;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "TimelineEvent".
 */
export interface TimelineEvent {
  id: string;
  date: number;
  label: string;
  lane?: number;
  symbol?: string | null;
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
 * via the `definition` "TimelinePeriod".
 */
export interface TimelinePeriod {
  id: string;
  start: number;
  end: number;
  label: string;
  lane?: number;
}
/**
 * A duration arrow between two dates, under the registers.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "TimelineSpan".
 */
export interface TimelineSpan {
  id: string;
  start: number;
  end: number;
  label: string;
}
/**
 * N varied stick figures (ages, expressions) picked from `seed`. Parts: `p<k>`.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Crowd".
 */
export interface Crowd {
  color?: string | null;
  role?: string | null;
  of?: string | null;
  in?: string | null;
  id: string;
  x: number;
  y: number;
  size?: "s" | "m";
  type: "crowd";
  n: number;
  seed?: number;
  per_row?: number;
  scale?: number;
}
/**
 * A grid of n silhouettes, colored by group (counts sum to n), with a legend built by
 * the code ("30 sur 100 (30 %)"). Parts: rows `r<k>`, `legend`.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "IconArray".
 */
export interface IconArray {
  color?: string | null;
  role?: string | null;
  of?: string | null;
  in?: string | null;
  id: string;
  x: number;
  y: number;
  size?: "s" | "m";
  type: "icon_array";
  n: number;
  cols?: number;
  /**
   * @minItems 2
   * @maxItems 4
   */
  groups: [IconGroup, IconGroup, ...IconGroup[]];
  style?: "silhouette" | "bonhomme";
  legend?: boolean;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "IconGroup".
 */
export interface IconGroup {
  label: string;
  count: number;
  color?: string | null;
  age?: ("enfant" | "jeune" | "adulte" | "age") | null;
}
/**
 * Cahier layout: a drawing block with its own local frame (0, 0 = its top-left corner).
 *
 * Placed by the code in the `figures` zone, top-aligned with the text block it goes with
 * (`with`), else under the previous figure (not above the last text block); `large` (S08n):
 * on figures + marge next to the text when it fits there, else (or `"plein"`) the whole
 * width, under the current text. Its items get `"in": <figure id>`; more items come
 * later with `{"do": "draw", "el": {..., "in": <figure id>}}`. It appears at once.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Figure".
 */
export interface Figure {
  type: "figure";
  id: string;
  w: number;
  h: number;
  with?: string | null;
  large?: boolean | "plein";
  zone?: ("visuel" | "fil") | null;
  /**
   * @maxItems 40
   */
  items?: (
    | Text
    | Math
    | ListEl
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
    | Use
    | Table
    | Tree
    | Flow
    | Timeline
    | Crowd
    | IconArray
  )[];
  fit?: number;
  /**
   * @minItems 2
   * @maxItems 2
   */
  shift?: [number, number];
}
/**
 * Draw more parts of an engine drawn earlier in the same step (row, branch, box...).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Reveal".
 */
export interface Reveal {
  do: "reveal";
  id: string;
  /**
   * @minItems 1
   * @maxItems 64
   */
  parts: [string, ...string[]];
  fade?: boolean;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Erase".
 */
export interface Erase {
  do: "erase";
  /**
   * @minItems 1
   * @maxItems 400
   */
  ids: [string | string, ...(string | string)[]];
}
/**
 * Highlight an element, or every piece of an engine part (`"arbre.m"`).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Highlight".
 */
export interface Highlight {
  do: "highlight";
  id: string;
  color?: string | null;
}
/**
 * Gribou points at an element or an engine part.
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
 * Cahier layout: a section title across the whole width; its step of the plan is shown
 * in progress (checked at the end of the step).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Section".
 */
export interface Section {
  do: "section";
  title: string;
  bold?: boolean;
}
/**
 * Cahier layout: cross out texts that became wrong or outdated (they stay in place).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Strike".
 */
export interface Strike {
  do: "strike";
  /**
   * @minItems 1
   * @maxItems 12
   */
  ids: [string, ...string[]];
  items?: number[] | null;
}
/**
 * Felt-pen emphasis traced while the sentence is said, that stays on the board (until the
 * target is erased), like on a teacher's copy (S08g):
 * circle (hand-drawn ellipse), underline, mark (fluo highlighter under the target), box
 * (frame around a block of text), tick (a check mark at the end of the line), cross (SN2: a
 * stroke through the target, terms that cancel out; an invalid one is left out by the code).
 *
 * id: an element or an engine part ("<engine>.<part>"); text: a piece of a text or a list
 * item (its `nth` occurrence, 1 by default) instead of the whole element (not for box).
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Mark".
 */
export interface Mark {
  do: "circle" | "underline" | "mark" | "box" | "tick" | "cross";
  id: string;
  text?: string | null;
  nth?: number;
  color?: string | null;
  pieces?: string[] | null;
}
/**
 * SN3: a short remark added later next to an element already on the board, with a small
 * arrow towards it (a legend, a unit, « attention au signe »).
 *
 * Replaced by the code with a small text placed near the target (`points_to`). A wrong one
 * (unknown or erased target, no room next to it) is left out by the code: never an error.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Annotate".
 */
export interface Annotate {
  do: "annotate";
  id: string;
  text: string;
  side?: "right" | "below" | "left" | "above";
  arrow?: boolean;
}
/**
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "Question".
 */
export interface Question {
  ask: string;
  at?: InZone | Anchor | Center | null;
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
  genre?: ("predire" | "calcul" | "qcm" | "completer" | "methode") | null;
  /**
   * @maxItems 3
   */
  erreurs?: TypicalError[];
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
 * Q5 (DECISIONS 13/12 1 h 50, point 1): a typical wrong answer to a question: the answer
 * or its form (`reponse`: a value, a choice, an expression), its cause in one sentence, the
 * way to take it up in one sentence. Recognised by the code in the student's answer.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "TypicalError".
 */
export interface TypicalError {
  reponse: string;
  cause?: string;
  reprise?: string;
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
/**
 * S14f: a new technical word of a step, pinned in the margin with its one-line definition.
 *
 * This interface was referenced by `Scenario`'s JSON-Schema
 * via the `definition` "NewWord".
 */
export interface NewWord {
  term: string;
  definition: string;
}
