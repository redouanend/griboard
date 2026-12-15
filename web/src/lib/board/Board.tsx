"use client";
// The board at one moment (a BoardState): SVG 1600 x 900, texts revealed left to right and
// drawings traced with a turquoise felt-pen tip; then the real boxes are checked (check.ts).
import { memo, useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type CSSProperties, type ReactNode } from "react";

import { fillLive, namesOf, type Env } from "@/lib/scenario/expr";
import type { Axes, Note, Question, Scenario } from "@/lib/scenario/types";
import { onOpen as onVisiteOpen } from "@/lib/visite/visite-steps";

import { boardWidth, GLIDE_S, moveOffset, movedBox, onOldPage, type Camera, type FigureMove } from "./camera";
import { pressMoved } from "@/lib/lesson/blocks";
import { markLine, type AnswerMark } from "@/lib/lesson/answer";
import { textWidth } from "./fonts";

import { checkBoxes, type BoxIssue } from "./check";
import { prewarm, texToSvg } from "./math";
import { MENU_GAP, menuPlace, revealShift } from "./menu-place";
import { dist, eraserMs, penAt, PEN_REST_MS, travelMs, wipedZone, type Pt } from "./gestures";
import { ANNOTATE_GAP, FLUO, MARK_INK, MARK_WIDTH, annotationArrow, boxPath, nearEdge, crossPath, ellipsePath, fitLoops, fluoBand, loopStart, seedOf as markSeed, shares, tickPath, underlinePath, unionBox } from "./marks";
import type { Annex, AskLayout, AxesLayout, Block, Box, ElLayout, FigureLayout, Layout, Line, ListLayout, MarkLayout, MathLayout, NoteLayout, Prepared, TextLayout } from "./prepared";
import { roughD, roughWidth, seedOf } from "./rough";
import { gridParts, inkBounds, partProgress, shapeParts, sidePoint, tickParts, type Part } from "./shapes";
import { asideMarks, headerEnv, type BoardState, type ElState, type Element, type MarkState } from "./state";
import { overflowScale } from "./fit";
import { BOARD_BG, BRAND, INK, baseline, fitTitle, layoutRuns, prefixWidth, splitRuns, texLive, type BoardFont, type Run } from "./text";

export type Theme = "light" | "dark";
export const TEXT_PAD = 4;
const SUBTITLE_Y = 828;

export interface ChoiceResult {
  index: number;
  correct: boolean;
  right?: number; // T4: the right choice (circled in green, always)
}

// T4: the verdict on a choice question, in the red and green already used by the board
export const WRONG_INK = "#D2553F";
export const RIGHT_INK = "#2E9E5B";

/** T4: the loops drawn round the choices once answered: the wrong one picked in red, the right
 * one in green, always (even when the student found it). */
export function choiceLoops(result: ChoiceResult | undefined): { index: number; verdict: "faux" | "juste" }[] {
  if (!result) return [];
  const right = result.right ?? (result.correct ? result.index : undefined);
  const out: { index: number; verdict: "faux" | "juste" }[] = [];
  if (!result.correct) out.push({ index: result.index, verdict: "faux" });
  if (right !== undefined) out.push({ index: right, verdict: "juste" });
  return out;
}

/** R43: the stamp of the verdict on a question's card, on its bottom edge from its left
 * (Gribou sits on the right corner when it asked): its top in the card's bottom padding
 * (ASK_PAD + TEXT_PAD = 20 under the content), its bottom in the gap under the card (ZONE_GAP
 * 16): it never covers the question nor the block below. */
export const STAMP_PX = 24;
export const STAMP_H = 34;
export function stampBox(card: Box, width: number): Box {
  const [x, y, , h] = card;
  return [x + TEXT_PAD + 12, y + h - 20, width + 28, STAMP_H];
}

function AnswerStamp({ card, mark, c }: { card: Box; mark: AnswerMark; c: Ctx }) {
  const text = markLine(mark);
  const [sx, sy, sw, sh] = stampBox(card, textWidth(text, STAMP_PX, c.font, true));
  const ink = mark.ok === true ? RIGHT_INK : mark.ok === false ? WRONG_INK : BRAND;
  const paper = c.theme === "dark" ? "#22302F" : "#FFFFFF";
  return (
    <g data-answer-mark={mark.ok === true ? "juste" : mark.ok === false ? "faux" : "attendue"} data-expected={mark.expected ?? ""} pointerEvents="none">
      <rect x={sx} y={sy} width={sw} height={sh} rx={sh / 2} fill={paper} stroke={ink} strokeWidth={2.5} />
      <text x={sx + 14} y={sy + sh / 2} dominantBaseline="central" fontFamily={`"${c.font.family}"`} fontSize={STAMP_PX}
        fontWeight={c.font.bold ? 700 : undefined} fill={ink}>{text}</text>
    </g>
  );
}

/** T4: a loop drawn by hand round a chip (a slightly tilted ellipse, not closed exactly). */
export function loopPath(x: number, y: number, w: number, h: number): string {
  const cx = x + w / 2;
  const cy = y + h / 2;
  const rx = w / 2 + 12;
  const ry = h / 2 + 9;
  const a0 = -2.6;
  const pts: string[] = [];
  for (let k = 0; k <= 28; k++) {
    const a = a0 + (k / 28) * (Math.PI * 2 + 0.35);
    const r = 1 + 0.03 * Math.sin(3 * a);
    pts.push(`${(cx + Math.cos(a) * rx * r).toFixed(1)} ${(cy + Math.sin(a) * ry * r - 2 * Math.cos(a)).toFixed(1)}`);
  }
  return `M${pts.join(" L")}`;
}

export type BlockActionName = "expliquer" | "simple" | "exemple";
// A1: our wordings (docs/recherche/identite-et-limites.md), never theirs
export const BLOCK_ACTIONS: readonly { action: BlockActionName; label: string }[] = [
  { action: "expliquer", label: "Explique-moi ça" },
  { action: "simple", label: "Encore plus simple" },
  { action: "exemple", label: "Montre un exemple" },
];
/** A1: the blocks a click selects (a text, a formula, a section title, a figure or a drawing);
 * never the « À toi » box (its choices are clicked) nor a sticky note (a click folds it). */
/** A1: what a screen reader says of an element of the notebook reached with Tab. */
export function blockLabel(kind: Block["kind"]): string {
  return kind === "figure" ? "Ce schéma : Entrée pour le menu" : kind === "section" ? "Ce titre : Entrée pour le menu" : "Ce passage : Entrée pour le menu";
}
export function selectableBlock(kind: Block["kind"]): boolean {
  return kind === "text" || kind === "section" || kind === "figure";
}
export const LONG_PRESS_MS = 450; // S13b: a long press on a phone shows the bar

export interface BoardProps {
  prepared: Prepared & { scenario: Scenario };
  state: BoardState;
  theme: Theme;
  font: BoardFont;
  dev?: boolean;
  rough?: number; // hand-drawn intensity (0: off, 1: default)
  openNotes: ReadonlySet<string>;
  onToggleNote?: (id: string) => void;
  onChoice?: (stepId: string, index: number) => void;
  choices?: Record<string, ChoiceResult>; // per step id
  marks?: Record<string, AnswerMark>; // R43: the verdict on a question's card, per step id
  onIssues?: (issues: BoxIssue[], checked: string[]) => void;
  shifts: Record<string, [number, number]>;
  onShift?: (id: string, d: [number, number]) => void;
  probe?: string; // changes at each probe instant of a motion: the boxes are checked again
  subtitle?: boolean; // plain sentence in the subtitle band (dev page; the lesson screen has its own)
  /** Cahier layout (S08e): the camera writes the viewBox and says what range to render;
   * without it, the whole notebook is shown (full-height capture). */
  camera?: Camera;
  /** Figures whose content is not generated yet: a reserved place is shown instead. */
  pendingFigures?: ReadonlySet<string>;
  /** S08f, S08f2: where each figure that moved is now (x, y, reduction); one soft transition. */
  figureMoves?: Readonly<Record<string, FigureMove>>;
  reduced?: boolean; // prefers-reduced-motion: shorter glides
  /** S13b: the actions on a block of the notebook (bar over its frame); undefined: no bar. */
  onBlockAction?: (block: string, action: BlockActionName) => void;
  /** S13b: a mini-step about a block: its first element → the block (a line joins them). */
  links?: Readonly<Record<string, string>>;
  /** S13v: the blocks pointed at while the tutor answers orally (a frame, nothing written). */
  pointed?: readonly string[];
  /** I3: how many elements the tutor erased at the student's request: when it grows, the
   * brush passes over the zone that was there (as when the lesson goes back). */
  wiped?: number;
  /** C2: colours set by the student (element → ink); a drawing of a figure takes its figure's. */
  inks?: Readonly<Record<string, string>>;
  /** C2: the writing size for the rest of the lesson in the « pages » layout (1: as laid out):
   * the view narrows round what is being written (the notebook has its camera). */
  zoom?: number;
  /** R27: an answer zone taken away by the student (its step): not drawn any more. */
  hiddenAnnexes?: ReadonlySet<string>;
  /** R27: the small cross of an answer zone (shown on hover and with the keyboard): the student
   * takes the zone and what is written in it off the board. Undefined: no cross. */
  onRemoveAnnex?: (steps: string[]) => void;
}

interface Ctx {
  theme: Theme;
  font: BoardFont;
  env: Env;
  lang: string;
  dark: Prepared["dark"];
  byId: Map<string, Element>;
  metrics: Prepared["metrics"];
  rough: number;
  inks?: Readonly<Record<string, string>>;
}

/** Every element by id, with group items and note sketches. */
export function indexElements(scenario: Scenario): Map<string, Element> {
  const out = new Map<string, Element>();
  const add = (el: Element) => {
    out.set(el.id, el);
    if (el.type === "group") el.items.forEach((c) => add(c as Element));
    if (el.type === "note") (el.sketch ?? []).forEach((c) => add(c as Element));
  };
  const beats = (bs: Scenario["steps"][number]["beats"]) =>
    bs.forEach((b) => (b.do ?? []).forEach((a) => a.do === "draw" && add(a.el)));
  for (const s of scenario.steps) {
    beats(s.beats);
    if (s.question) beats(s.question.solution as typeof s.beats);
  }
  return out;
}

function colorOf(c: Ctx, id: string, field: "color" | "fill" | "fill2"): string {
  const el = c.byId.get(id) as { color?: string | null; fill?: string | null; fill2?: string | null } | undefined;
  const within = (el as { in?: string | null } | undefined)?.in;
  const ink = field === "fill2" ? undefined : (c.inks?.[id] ?? (within ? c.inks?.[within] : undefined));
  if (ink) return ink; // C2: the colour the student asked for
  const own = field === "fill2" ? el?.fill2 : field === "fill" ? (el?.fill ?? el?.color) : el?.color;
  if (c.theme === "dark") {
    const d = c.dark[id] as Record<string, string> | undefined;
    const dk = field === "fill2" ? d?.fill2 : field === "fill" ? (d?.fill ?? (el?.fill ? undefined : d?.color)) : d?.color;
    return dk ?? own ?? INK.dark;
  }
  return own ?? INK.light;
}

/** C2: the « pages » view with the writing `zoom` times bigger, round the element being
 * written (else the centre), kept inside the board. */
export function pagesView(zoom: number, lay: unknown): string {
  if (!(zoom > 0) || zoom === 1) return "0 0 1600 900";
  const w = 1600 / zoom;
  const h = 900 / zoom;
  const box = (lay as { box?: number[] } | undefined)?.box;
  const cx = box && box.length >= 4 ? box[0] + box[2] / 2 : 800;
  const cy = box && box.length >= 4 ? box[1] + box[3] / 2 : 450;
  const x = zoom > 1 ? Math.max(0, Math.min(1600 - w, cx - w / 2)) : 800 - w / 2;
  const y = zoom > 1 ? Math.max(0, Math.min(900 - h, cy - h / 2)) : 450 - h / 2;
  return [x, y, w, h].map((v) => Math.round(v * 10) / 10).join(" ");
}

const pid = (part: Part, i: number) => `${part.fill ?? part.stroke}-${i}-${Math.round(part.len)}`;

/** Fill of a part: plain, vertical gradient or hatched (lines clipped to the shape). */
function FillPart({ part, i, op, c, clip }: { part: Part; i: number; op: number; c: Ctx; clip?: string }) {
  const fill = part.solid ? colorOf(c, part.fill!, "color") : colorOf(c, part.fill!, "fill");
  if (part.hatch) {
    const id = `h-${pid(part, i)}`;
    const [x0, y0, x1, y1] = part.hatch.box;
    const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2; // prettier-ignore
    const half = Math.hypot(x1 - x0, y1 - y0) / 2;
    const lines: string[] = [];
    for (let o = -half; o <= half; o += part.hatch.gap) lines.push(`M${cx - half} ${cy + o}H${cx + half}`);
    return (
      <g transform={part.transform} clipPath={clip} opacity={op}>
        <clipPath id={id}><path d={part.d} /></clipPath>
        <g clipPath={`url(#${id})`}>
          <path d={part.d} fill={fill} fillOpacity={0.12} stroke="none" />
          <path d={lines.join("")} transform={`rotate(${-part.hatch.angle} ${cx} ${cy})`} stroke={fill} strokeWidth={1.6} fill="none" />
        </g>
      </g>
    );
  }
  if (part.fill2) {
    const id = `g-${pid(part, i)}`;
    return (
      <g transform={part.transform} clipPath={clip}>
        <defs>
          <linearGradient id={id} x1={0} y1={0} x2={0} y2={1}>
            <stop offset="0" stopColor={fill} />
            <stop offset="1" stopColor={colorOf(c, part.fill2, "fill2")} />
          </linearGradient>
        </defs>
        <path d={part.d} fill={`url(#${id})`} fillOpacity={op} stroke="none" />
      </g>
    );
  }
  return <path d={part.d} transform={part.transform} clipPath={clip} fill={fill} fillOpacity={op} stroke="none" />;
}

// --- Drawings -------------------------------------------------------------------------------

function Parts({ parts, p, fade, c, tip }: { parts: Part[]; p: number; fade: boolean; c: Ctx; tip: boolean }) {
  const prog = partProgress(parts, p, fade);
  const active = tip && !fade ? prog.findIndex((x, i) => x > 0 && x < 1 && parts[i].stroke && !parts[i].thin) : -1;
  return (
    <>
      {parts.map((part, i) => {
        const pp = prog[i];
        if (pp <= 0) return null;
        const clip = part.clip ? `url(#clip-${part.clip.join("-").replace(/\./g, "_")})` : undefined;
        if (part.fill && !part.stroke) {
          return <FillPart key={i} part={part} i={i} op={part.fillOpacity * pp} c={c} clip={clip} />;
        }
        const color = colorOf(c, part.stroke!, "color");
        const seed = seedOf(`${part.stroke}:${i}`);
        const wobble = c.rough > 0 && part.pts && !part.thin;
        const d = wobble ? roughD(part.pts!, !!part.closed, seed, c.rough) : part.d;
        const width = wobble ? roughWidth(part.width, seed, c.rough) : part.width;
        const pattern = part.dots ? "0.5 7" : "12 9";
        const traced = fade || pp >= 1 ? {} : { strokeDasharray: "1 1", strokeDashoffset: 1 - pp };
        const tipAttr = i === active ? { "data-tip": "path", "data-p": pp } : {};
        if ((part.dash || part.dots) && !fade && pp < 1) {
          // dashed and being traced: the dashes are revealed by a traced mask
          const id = `m${i}-${Math.round(part.len)}`;
          return (
            <g key={i} transform={part.transform} clipPath={clip}>
              <mask id={id} maskUnits="userSpaceOnUse" x={0} y={0} width={1600} height={900}>
                <path d={d} pathLength={1} stroke="#fff" strokeWidth={width + 4} fill="none" {...traced} {...tipAttr} />
              </mask>
              <path d={d} stroke={color} strokeWidth={width} strokeDasharray={pattern} fill="none" strokeLinecap="round" mask={`url(#${id})`} />
            </g>
          );
        }
        return (
          <path key={i} d={d} transform={part.transform} clipPath={clip} pathLength={1}
            stroke={color} strokeWidth={width} strokeOpacity={part.thin ? 0.25 : part.dots ? 0.8 : fade ? pp : 1}
            fill="none" strokeLinecap="round" strokeLinejoin="round"
            {...(part.dash || part.dots ? { strokeDasharray: pp >= 1 ? pattern : undefined, pathLength: undefined } : traced)}
            {...tipAttr} />
        );
      })}
    </>
  );
}

function clipDefs(parts: Part[]): ReactNode[] {
  const seen = new Set<string>();
  const out: ReactNode[] = [];
  for (const p of parts) {
    if (!p.clip) continue;
    const id = `clip-${p.clip.join("-").replace(/\./g, "_")}`;
    if (seen.has(id)) continue;
    seen.add(id);
    const [x, y, w, h] = p.clip;
    out.push(
      <clipPath key={id} id={id}>
        <rect x={x} y={y} width={w} height={h} />
      </clipPath>,
    );
  }
  return out;
}

function Label({ text, x, y, px, align, c, color }: { text: string; x: number; y: number; px: number; align: "start" | "middle" | "end"; c: Ctx; color: string }) {
  // (x, y): anchor; y is the vertical centre of the label (as in shapes.axes_ink)
  const h = c.metrics.line * px;
  if (text.includes("$")) {
    // inline formulas ("$u_C$ (V)"): the same runs as a text line
    const { runs, w } = layoutRuns(text, px, c.font, c.env, c.lang);
    const left = align === "start" ? x : align === "end" ? x - w : x - w / 2;
    const base = baseline(y - h / 2, h, px, c.metrics, c.font);
    return (
      <g data-label={text}>
        {runs.map((run, j) =>
          run.kind === "text" ? (
            <TextRun key={j} run={run} x={left + run.x} y={base} px={px} c={c} color={color} />
          ) : (
            <svg key={j} x={left + run.x} y={base - run.svg!.ascent * px} width={run.w} height={run.svg!.h * px}
              viewBox={run.svg!.viewBox} overflow="visible" style={{ color }} dangerouslySetInnerHTML={{ __html: run.svg!.inner }} />
          ),
        )}
      </g>
    );
  }
  return (
    <text x={x} y={baseline(y - h / 2, h, px, c.metrics, c.font)}
      fontFamily={`"${c.font.family}"`} fontSize={px} fill={color} textAnchor={align} style={{ whiteSpace: "pre" }}>
      {text}
    </text>
  );
}

function AxesEl({ e, el, lay, c }: { e: ElState; el: Axes; lay: AxesLayout; c: Ctx }) {
  const xs = lay.xticks.map((t) => t.at);
  const ys = lay.yticks.map((t) => t.at);
  const parts = [
    ...(el.grid ? gridParts(el, xs, ys) : []),
    ...shapeParts(el, c.env, () => undefined),
    ...tickParts(el, xs, ys, lay.tick),
  ];
  const labels = e.fade ? e.draw : Math.max(0, (e.draw - 0.75) / 0.25);
  const color = colorOf(c, el.id, "color");
  return (
    <g data-el={el.id}>
      <Parts parts={parts} p={e.fade ? e.draw : Math.min(1, e.draw / 0.75)} fade={e.fade} c={c} tip />
      {labels > 0 && (
        <g opacity={labels}>
          {lay.xticks.map((t) => <Label key={`x${t.at}`} text={t.label} x={t.at} y={lay.xticks_y} px={lay.px} align="middle" c={c} color={color} />)}
          {lay.yticks.map((t) => <Label key={`y${t.at}`} text={t.label} x={lay.yticks_x} y={t.at} px={lay.px} align="end" c={c} color={color} />)}
          {lay.xlabel && el.xlabel && <Label text={el.xlabel} x={lay.xlabel[0]} y={lay.xlabel[1]} px={lay.px} align="end" c={c} color={color} />}
          {lay.ylabel && el.ylabel && <Label text={el.ylabel} x={lay.ylabel[0]} y={lay.ylabel[1]} px={lay.px} align="start" c={c} color={color} />}
        </g>
      )}
    </g>
  );
}

// --- Texts ----------------------------------------------------------------------------------

interface Row {
  x: number; // start of the line on the board
  top: number;
  h: number;
  px: number;
  text: string;
  bold?: boolean; // the whole element is bold (a section title, `"bold": true`)
}

/** A plain run of a line; bold (S08g) is weight 700 in a font that has it, else a simulated
 * bold (a thin outline of the letters) stretched to the width the validator measured. */
function TextRun({ run, x, y, px, c, color }: { run: Run; x: number; y: number; px: number; c: Ctx; color: string }) {
  const fake = run.bold && !c.font.bold;
  return (
    <text x={x} y={y} fontFamily={`"${c.font.family}"`} fontSize={px} fill={color} style={{ whiteSpace: "pre" }}
      fontWeight={run.bold && c.font.bold ? 700 : undefined}
      {...(fake ? { stroke: color, strokeWidth: px * 0.035, strokeLinejoin: "round" as const, textLength: run.w, lengthAdjust: "spacing" } : {})}
      data-bold={run.bold ? "1" : undefined}>
      {run.text}
    </text>
  );
}

/** Rendered rows (one per resolved line) and the left-to-right reveal of all of them. */
function Rows({ id, rows, p, c, color, tip }: { id: string; rows: Row[]; p: number; c: Ctx; color: string; tip: boolean }) {
  const laid = rows.map((r) => ({ ...r, ...layoutRuns(r.text, r.px, c.font, c.env, c.lang, r.bold) }));
  const total = laid.reduce((n, r) => n + Math.max(r.w, 1), 0);
  let cursor = p * total;
  const clipId = `reveal-${id}`;
  const rects: ReactNode[] = [];
  let tipAt: [number, number] | null = null;
  laid.forEach((r, i) => {
    const shown = Math.min(Math.max(r.w, 1), Math.max(0, cursor));
    cursor -= Math.max(r.w, 1);
    if (shown > 0) rects.push(<rect key={i} x={r.x - 8} y={r.top - 8} width={shown + 8} height={r.h + 16} />);
    if (shown > 0 && shown < Math.max(r.w, 1)) tipAt = [r.x + shown, baseline(r.top, r.h, r.px, c.metrics, c.font)];
  });
  const revealing = p < 1;
  return (
    <>
      {revealing && <clipPath id={clipId}>{rects}</clipPath>}
      <g clipPath={revealing ? `url(#${clipId})` : undefined} data-content={id}>
        {laid.map((r, i) => {
          const base = baseline(r.top, r.h, r.px, c.metrics, c.font);
          return (
            <g key={i}>
              {r.runs.map((run, j) =>
                run.kind === "text" ? (
                  <TextRun key={j} run={run} x={r.x + run.x} y={base} px={r.px} c={c} color={color} />
                ) : (
                  <svg key={j} x={r.x + run.x} y={base - run.svg!.ascent * r.px} width={run.w} height={run.svg!.h * r.px}
                    viewBox={run.svg!.viewBox} overflow="visible" style={{ color }} dangerouslySetInnerHTML={{ __html: run.svg!.inner }} />
                ),
              )}
            </g>
          );
        })}
      </g>
      {tip && tipAt && <circle data-tip="point" cx={tipAt[0]} cy={tipAt[1]} r={0} />}
    </>
  );
}

function linesRows(lines: Line[], x: number, top: number, px: number, bold?: boolean): Row[] {
  return lines.map((l) => ({ x, top: top + l.y, h: l.h, px, text: l.text, bold }));
}

function boxOf(lay: { box: Box }, shift?: [number, number]): Box {
  const [x, y, w, h] = lay.box;
  return shift ? [x + shift[0], y + shift[1], w, h] : [x, y, w, h];
}

/** Highlight of a formula: one band fitted to the ink MathJax drew (not to the estimated box,
 * which is up to 40 % wider), swept left to right. */
function InkHighlight({ e, x, y, w, h }: { e: ElState; x: number; y: number; w: number; h: number }) {
  if (!e.hl) return null;
  const pad = 6;
  return (
    <rect data-highlight={e.id} data-tap={e.hl.p < 1 ? e.id : undefined} x={x - pad} y={y - pad / 2} width={(w + 2 * pad) * e.hl.p} height={h + pad} rx={6}
      fill={e.hl.color ?? "#FFE066"} opacity={0.45} />
  );
}

/** Highlight of a text or a list: one band per written line (a list mark and the first line
 * of its item make one band), swept left to right and line after line. */
function LinesHighlight({ e, rows, c }: { e: ElState; rows: Row[]; c: Ctx }) {
  if (!e.hl) return null;
  const bands: { x0: number; x1: number; top: number; h: number }[] = [];
  for (const r of rows) {
    const w = layoutRuns(r.text, r.px, c.font, c.env, c.lang, r.bold).w;
    const same = bands.find((b) => Math.abs(b.top - r.top) < 0.5);
    if (same) {
      same.x0 = Math.min(same.x0, r.x);
      same.x1 = Math.max(same.x1, r.x + w);
    } else bands.push({ x0: r.x, x1: r.x + w, top: r.top, h: r.h });
  }
  const pad = 6;
  const total = bands.reduce((n, b) => n + b.x1 - b.x0 + 2 * pad, 0);
  let left = e.hl.p * total;
  return (
    <g data-highlight={e.id}>
      {bands.map((b, i) => {
        const full = b.x1 - b.x0 + 2 * pad;
        const shown = Math.max(0, Math.min(full, left));
        left -= full;
        return shown > 0 ? (
          <rect key={i} x={b.x0 - pad} y={b.top + b.h * 0.12} width={shown} height={b.h * 0.76} rx={6}
            fill={e.hl!.color ?? "#FFE066"} opacity={0.45} />
        ) : null;
      })}
    </g>
  );
}

/** Ink segments of the written lines of a text (one per row), at mid-height of the letters. */
function strikeLines(rows: Row[], c: Ctx): { x0: number; x1: number; y: number }[] {
  return rows
    .map((r) => ({ r, w: layoutRuns(r.text, r.px, c.font, c.env, c.lang, r.bold).w }))
    .filter(({ w }) => w > 1)
    .map(({ r, w }) => ({ x0: r.x - 4, x1: r.x + w + 4, y: baseline(r.top, r.h, r.px, c.metrics, c.font) - r.px * 0.3 }));
}

/** Struck text (cahier): one felt-pen stroke per line, slightly rising, thin enough for the
 * text to stay readable; traced left to right, line after line. */
function StrikeMark({ id, p, lines }: { id: string; p: number; lines: { x0: number; x1: number; y: number }[] }) {
  const total = lines.reduce((n, l) => n + l.x1 - l.x0, 0);
  const starts = lines.map((_, i) => lines.slice(0, i).reduce((n, l) => n + l.x1 - l.x0, 0));
  return (
    <g data-strike={id} pointerEvents="none">
      {lines.map((l, i) => {
        const len = l.x1 - l.x0;
        const shown = Math.max(0, Math.min(len, p * total - starts[i]));
        if (shown <= 0) return null;
        const k = shown / len;
        const lift = Math.min(10, len * 0.02); // the stroke rises a little to the right
        return <path key={i} d={`M${l.x0} ${l.y + lift / 2} L${l.x0 + shown} ${l.y + lift / 2 - lift * k}`}
          stroke="#D2553F" strokeWidth={3.2} strokeOpacity={0.85} strokeLinecap="round" fill="none" />;
      })}
    </g>
  );
}

// --- Felt-pen marks (S08g) ------------------------------------------------------------------

/** Pieces of a mark where they are drawn now: the lines of a text measured again in the chosen
 * font (spans), the ink MathJax drew for a formula, else the API's boxes (drawings, parts). */
function markPieces(m: MarkState, ml: MarkLayout, lay: ElLayout | undefined, el: Element | undefined, c: Ctx, shift?: [number, number], move?: [number, number]): Box[] {
  const [mx, my] = move ?? [0, 0];
  if (ml.spans && lay && (lay.kind === "text" || lay.kind === "list")) {
    const [bx, by] = boxOf(lay, shift);
    const out: Box[] = [];
    for (const s of ml.spans) {
      let x = bx + TEXT_PAD + mx;
      let top = by + TEXT_PAD + my;
      let line: Line | undefined;
      if (lay.kind === "text") line = lay.lines[s.line];
      else {
        const item = lay.items[s.item];
        line = item?.lines[s.line];
        x += lay.indent;
        top += item?.y ?? 0;
      }
      if (!line) continue;
      const x0 = x + prefixWidth(line.text, s.from, lay.px, c.font, c.env, c.lang, lay.bold);
      const x1 = x + prefixWidth(line.text, s.to, lay.px, c.font, c.env, c.lang, lay.bold);
      out.push([x0, top + line.y, Math.max(1, x1 - x0), line.h]);
    }
    if (out.length) return out;
  }
  if (lay?.kind === "math" && el && "tex" in el && !m.act.pieces) {
    const [x, y, , h] = boxOf(lay, shift);
    const svg = texToSvg(texLive(el.tex, c.env, c.lang), true, c.font.key);
    const sh = svg.h * lay.px;
    const top = y + TEXT_PAD + Math.max(0, (h - 2 * TEXT_PAD - sh) / 2) + my;
    // S13f: round the ink really drawn (a hand-drawn root can go past MathJax's box)
    const [ix, iy, iw, ih] = svg.ink ?? [0, 0, svg.w, svg.h];
    return [[x + TEXT_PAD + mx + ix * lay.px, top + iy * lay.px, iw * lay.px, ih * lay.px]];
  }
  return ml.pieces;
}

/** Boxes a circle mark goes round: a piece of a text cut by a line break, one loop per line;
 * else one loop around it all. */
function loopBoxes(m: MarkState, pieces: Box[]): Box[] {
  return m.act.text ? pieces : [unionBox(pieces)];
}

function MarkShape({ m, pieces, theme, opacity, tight, levels }: { m: MarkState; pieces: Box[]; theme: Theme; opacity: number; tight: boolean; levels?: number[] }) {
  const kind = m.act.do;
  const seed = markSeed(m.key);
  if (kind === "mark") {
    const fluo = FLUO[theme];
    const bands = pieces.map(fluoBand);
    const ks = shares(bands.map((b) => b[2]), m.p);
    return (
      <g data-mark={kind} data-mark-of={m.target} pointerEvents="none" opacity={opacity}>
        {bands.map((b, i) => ks[i] > 0 && (
          <rect key={i} x={b[0]} y={b[1]} width={b[2] * ks[i]} height={b[3]} rx={b[3] * 0.35}
            fill={m.act.color ?? fluo.color} opacity={fluo.opacity} />
        ))}
      </g>
    );
  }
  let paths: { d: string; len: number }[];
  if (kind === "circle") {
    // S13f: loops that contain the corners, tighter where two would touch (fitLoops)
    const boxes = loopBoxes(m, pieces);
    paths = boxes.map((b, i) => ({ d: ellipsePath(b, seed, levels?.[i]), len: b[2] + b[3] }));
  } else if (kind === "underline") {
    paths = pieces.map((b, i) => ({ d: underlinePath(b, seed + i, tight), len: b[2] }));
  } else if (kind === "cross") {
    paths = pieces.map((b, i) => ({ d: crossPath(b, seed + i), len: b[2] }));
  } else if (kind === "box") {
    const b = unionBox(pieces);
    paths = [{ d: boxPath(pieces, seed), len: b[2] + b[3] }];
  } else {
    paths = [{ d: tickPath(pieces), len: 1 }];
  }
  const ks = shares(paths.map((p) => p.len), m.p);
  return (
    <g data-mark={kind} data-mark-of={m.target} data-mark-done={m.p >= 1 ? "1" : undefined}
      data-mark-boxes={kind === "circle" || kind === "box" ? JSON.stringify(kind === "box" ? [unionBox(pieces)] : loopBoxes(m, pieces)) : undefined}
      data-loop-tighter={kind === "circle" ? JSON.stringify(loopBoxes(m, pieces).map((b, i) => (levels?.[i] ?? loopStart(b)) - loopStart(b))) : undefined}
      pointerEvents="none" opacity={opacity}>
      {paths.map((p, i) => ks[i] > 0 && (
        <path key={i} d={p.d} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - ks[i]}
          {...(ks[i] < 1 ? { "data-tip": "path", "data-p": ks[i] } : {})}
          stroke={m.act.color ?? MARK_INK[theme]} strokeWidth={MARK_WIDTH} strokeLinecap="round" strokeLinejoin="round"
          strokeOpacity={0.9} fill="none" />
      ))}
    </g>
  );
}

/** An aside block (S08i): a pale card like a sticky note, behind its text, in the right-hand
 * column; it shows up quickly, before the text is written on it. */
/** SN2: the brush that wipes a zone (a step back): a pale veil that fades while a felt brush
 * crosses the zone once; with reduced motion, the veil alone, very short. */
function Eraser({ box, ms, reduced, dark }: { box: Box; ms: number; reduced: boolean; dark: boolean }) {
  const [x, y, w, h] = box;
  const bh = Math.max(36, Math.min(h + 16, 120));
  const style = { animationDuration: `${ms}ms`, "--wipe-dx": `${w + 24}px`, "--wipe-dy": `${Math.max(0, h - bh + 16)}px` } as CSSProperties;
  return (
    <g data-eraser data-eraser-ms={ms} pointerEvents="none">
      <rect className="eraser-veil" x={x - 8} y={y - 8} width={w + 16} height={h + 16} rx={10} fill={dark ? "#3A4148" : "#FFFFFF"} style={style} />
      {!reduced && (
        <g className="eraser-brush" style={style}>
          <rect x={x - 30} y={y - 8} width={34} height={bh} rx={7} fill={dark ? "#8A949B" : "#6B7780"} />
          <rect x={x - 30} y={y - 8} width={9} height={bh} rx={4} fill={dark ? "#C9D1D6" : "#39434A"} />
        </g>
      )}
    </g>
  );
}

const PAPER_TOP = 4000; // C3: paper above the first line too: behind the top pills, the board itself
const PAPER_SIDE = 4000; // S11h: paper on each side of the notebook (virtual px)
const ASIDE_CARD = { light: "#FFF5D6", dark: "#3A3524" };

function AsideCard({ id, card, p, c }: { id: string; card: Box; p: number; c: Ctx }) {
  const [x, y, w, h] = card;
  const tilt = -0.5 + 0.3 * Math.sin(markSeed(id));
  const fill = ASIDE_CARD[c.theme];
  return (
    <g data-aside={id} opacity={Math.min(1, p * 4)} transform={`rotate(${tilt.toFixed(2)} ${x + w / 2} ${y + h / 2})`}>
      <rect x={x + 3} y={y + 4} width={w} height={h} rx={3} fill="#000" opacity={0.07} />
      <rect x={x} y={y} width={w} height={h} rx={3} fill={fill} />
    </g>
  );
}

/** Light highlight under the item of the section in progress, ticks after the finished ones. */
function AsideProgressMarks({ e, itemRows, c }: { e: ElState; itemRows: Row[][]; c: Ctx }) {
  const { ticks, current } = asideMarks(e.aside!, itemRows.length);
  const ink = MARK_INK[c.theme];
  const fluo = FLUO[c.theme];
  const pieces = (rows: Row[]): Box[] => rows.map((r) => [r.x, r.top, layoutRuns(r.text, r.px, c.font, c.env, c.lang, r.bold).w, r.h]);
  return (
    <g data-aside-progress={e.id}>
      {current !== null && e.draw >= 1 &&
        pieces(itemRows[current]).map((b, i) => {
          const [bx, by, bw, bh] = fluoBand(b);
          return <rect key={i} data-aside-current={current} x={bx} y={by} width={bw} height={bh} rx={3} fill={fluo.color} opacity={fluo.opacity * 0.6} />;
        })}
      {ticks.map((p, k) =>
        p > 0 && itemRows[k]?.length ? (
          <path key={k} data-aside-tick={k} d={tickPath(pieces(itemRows[k]))} fill="none" stroke={ink} strokeWidth={MARK_WIDTH}
            strokeLinecap="round" strokeLinejoin="round" pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - p} />
        ) : null,
      )}
    </g>
  );
}

function TextEl({ e, lay, c, tip, shift, dev }: { e: ElState; lay: TextLayout | ListLayout; c: Ctx; tip: boolean; shift?: [number, number]; dev?: boolean }) {
  const box = boxOf(lay, shift);
  const [x, y] = box;
  const px = lay.px;
  const color = colorOf(c, e.id, "color");
  let rows: Row[];
  let itemRows: Row[][] = [];
  if (lay.kind === "text") {
    rows = linesRows(lay.lines, x + TEXT_PAD, y + TEXT_PAD, px, lay.bold);
  } else {
    itemRows = lay.items.map((item) => linesRows(item.lines, x + TEXT_PAD + lay.indent, y + TEXT_PAD + item.y, px, lay.bold));
    rows = lay.items.flatMap((item, k) => {
      const top = y + TEXT_PAD + item.y;
      return [{ x: x + TEXT_PAD, top, h: item.lines[0]?.h ?? px, px, text: item.mark }, ...itemRows[k]];
    });
  }
  const tilt = "tilt" in lay ? lay.tilt : undefined;
  const [cx, cy] = [box[0] + box[2] / 2, box[1] + box[3] / 2];
  // R25: a line wider than its box is drawn reduced to it, never out of its card or zone
  const fit = lay.kind === "text" ? overflowScale(lay.lines, box[2], TEXT_PAD) : overflowScale(lay.items.flatMap((i) => i.lines), box[2], TEXT_PAD, lay.indent);
  const squeeze = fit < 1 ? `translate(${x} ${y}) scale(${fit}) translate(${-x} ${-y})` : undefined;
  const transform = tilt ? `translate(${cx} ${cy}) rotate(${tilt[0]}) skewX(${tilt[1]}) translate(${-cx} ${-cy})` : undefined;
  return (
    <g data-el={e.id} data-fit={fit < 1 ? fit.toFixed(3) : undefined} opacity={e.fade ? e.draw : 1} transform={transform}>
      {lay.aside && <AsideCard id={e.id} card={shift ? [lay.aside[0] + shift[0], lay.aside[1] + shift[1], lay.aside[2], lay.aside[3]] : lay.aside} p={e.fade ? 1 : e.draw} c={c} />}
      <g transform={squeeze}>
      {e.aside && <AsideProgressMarks e={e} itemRows={itemRows} c={c} />}
      <LinesHighlight e={e} rows={rows} c={c} />
      <Rows id={e.id} rows={rows} p={e.fade ? 1 : e.draw} c={c} color={color} tip={tip && !e.fade} />
      {e.strike > 0 && <StrikeMark id={e.id} p={e.strike} lines={strikeLines(rows, c)} />}
      {e.itemStrike && e.itemStrike.p > 0 && (
        <StrikeMark id={`${e.id}-items`} p={e.itemStrike.p} lines={e.itemStrike.items.flatMap((k) => (itemRows[k] ? strikeLines(itemRows[k], c) : []))} />
      )}
      </g>
      {dev && <rect data-plan={e.id} x={box[0]} y={box[1]} width={box[2]} height={box[3]} fill="none" stroke="#9aa" strokeDasharray="3 4" strokeWidth={1} />}
    </g>
  );
}

function MathEl({ e, el, lay, c, tip, shift, dev }: { e: ElState; el: { tex: string }; lay: MathLayout; c: Ctx; tip: boolean; shift?: [number, number]; dev?: boolean }) {
  const box = boxOf(lay, shift);
  const [x, y, , h] = box;
  const svg = texToSvg(texLive(el.tex, c.env, c.lang), true, c.font.key);
  const w = svg.w * lay.px;
  const sh = svg.h * lay.px;
  const top = y + TEXT_PAD + Math.max(0, (h - 2 * TEXT_PAD - sh) / 2);
  const p = e.fade ? 1 : e.draw;
  const color = colorOf(c, e.id, "color");
  const clipId = `reveal-${e.id}`;
  return (
    <g data-el={e.id} opacity={e.fade ? e.draw : 1}>
      <InkHighlight e={e} x={x + TEXT_PAD} y={top} w={w} h={sh} />
      {p < 1 && (
        <clipPath id={clipId}>
          <rect x={x} y={y - 8} width={TEXT_PAD + w * p} height={h + 16} />
        </clipPath>
      )}
      <g clipPath={p < 1 ? `url(#${clipId})` : undefined} data-content={e.id}>
        <svg x={x + TEXT_PAD} y={top} width={w} height={sh} viewBox={svg.viewBox} overflow="visible" style={{ color }} dangerouslySetInnerHTML={{ __html: svg.inner }} />
      </g>
      {tip && !e.fade && p > 0 && p < 1 && <circle data-tip="point" cx={x + TEXT_PAD + w * p} cy={top + sh / 2} r={0} />}
      {e.strike > 0 && <StrikeMark id={e.id} p={e.strike} lines={[{ x0: x + TEXT_PAD - 4, x1: x + TEXT_PAD + w + 4, y: top + sh * 0.55 }]} />}
      {dev && <rect data-plan={e.id} x={box[0]} y={box[1]} width={box[2]} height={box[3]} fill="none" stroke="#9aa" strokeDasharray="3 4" strokeWidth={1} />}
    </g>
  );
}

function AskEl({ e, lay, c, stepId, onChoice, result, mark, shift, dev }: { e: ElState; lay: AskLayout; c: Ctx; stepId: string; onChoice?: BoardProps["onChoice"]; result?: ChoiceResult; mark?: AnswerMark; shift?: [number, number]; dev?: boolean }) {
  const box = boxOf(lay, shift);
  const [x, y, w, h] = box;
  const dark = c.theme === "dark";
  const color = dark ? INK.dark : INK.light;
  const bx = x + TEXT_PAD;
  const by = y + TEXT_PAD;
  return (
    <g data-el={e.id} opacity={e.draw}>
      <rect x={bx} y={by} width={w - 2 * TEXT_PAD} height={h - 2 * TEXT_PAD} rx={14}
        fill={dark ? "#173A3E" : "#DDF2F3"} stroke={BRAND} strokeWidth={2.5} />
      <g data-content={e.id}>
        <Rows id={`${e.id}-label`} rows={[{ x: x + lay.label.x, top: y + lay.label.y, h: lay.label.h, px: lay.label.px, text: lay.label.text }]} p={1} c={c} color={BRAND} tip={false} />
        <Rows id={`${e.id}-ask`} rows={linesRows(lay.ask.lines, x + lay.ask.x, y + lay.ask.y, lay.px)} p={1} c={c} color={color} tip={false} />
        {lay.chips.map((chip) => {
          const picked = result?.index === chip.index;
          const fill = picked ? (result!.correct ? RIGHT_INK : WRONG_INK) : dark ? "#22302F" : "#FFFFFF";
          return (
            <g key={chip.index} data-choice={chip.index} style={{ cursor: onChoice ? "pointer" : undefined }}
              onClick={() => onChoice?.(stepId, chip.index)}>
              <rect x={x + chip.x} y={y + chip.y} width={chip.w} height={chip.h} rx={chip.h / 2}
                fill={fill} stroke={picked ? fill : BRAND} strokeWidth={2} />
              <Rows id={`${e.id}-c${chip.index}`} rows={linesRows(chip.lines, x + chip.x + 12, y + chip.y, lay.px)} p={1} c={c} color={picked ? "#FFFFFF" : color} tip={false} />
            </g>
          );
        })}
        {choiceLoops(result).map(({ index, verdict }) => {
          const chip = lay.chips.find((c) => c.index === index);
          if (!chip) return null;
          return (
            <path key={`loop-${verdict}`} data-verdict={verdict} data-verdict-choice={index} d={loopPath(x + chip.x, y + chip.y, chip.w, chip.h)}
              fill="none" stroke={verdict === "juste" ? RIGHT_INK : WRONG_INK} strokeWidth={3.5} strokeLinecap="round" strokeLinejoin="round" pointerEvents="none" />
          );
        })}
      </g>
      {mark && <AnswerStamp card={box} mark={mark} c={c} />}
      {dev && <rect data-plan={e.id} x={x} y={y} width={w} height={h} fill="none" stroke="#9aa" strokeDasharray="3 4" strokeWidth={1} />}
    </g>
  );
}

/** Lined paper of an unfolded note: a rule under every text line (and on down the sheet), and
 * a red margin. */
function Ruled({ lay, dark }: { lay: NoteLayout; dark: boolean }) {
  const [ux, uy, uw, uh] = lay.unfolded;
  const first = lay.lines[0];
  const step = (first?.lines[0]?.h ?? lay.px * 1.3);
  let y = uy + (first ? first.y + (first.lines[0]?.h ?? step) : (lay.title ? lay.title.y + step * 2 : step * 2));
  const rules: number[] = [];
  while (y < uy + uh - 8) {
    rules.push(y);
    y += step;
  }
  const blue = dark ? "#7C8DA6" : "#A9C4E8";
  return (
    <g data-note-ruled="">
      {rules.map((ry) => <line key={ry} x1={ux + 8} y1={ry} x2={ux + uw - 8} y2={ry} stroke={blue} strokeWidth={1} opacity={0.7} />)}
      <line x1={ux + 16} y1={uy + 6} x2={ux + 16} y2={uy + uh - 6} stroke="#E57373" strokeWidth={1.2} opacity={0.7} />
    </g>
  );
}

function NoteEl({ e, el, lay, c, open, onToggle }: { e: ElState; el: Note; lay: NoteLayout; c: Ctx; open: boolean; onToggle?: (id: string) => void }) {
  const dark = c.theme === "dark";
  // the dark note stays "paper": pale desaturated yellow, dark ink
  const paper = dark ? "#E9E2C4" : "#FFF4C2";
  const ink = dark ? (el.color ?? INK.light) : colorOf(c, el.id, "color");
  if (lay.block === "note") return <NoteSheet e={e} el={el} lay={lay} c={c} paper={paper} ink={ink} dark={dark} />;
  const [fx, fy, fw, fh] = lay.folded;
  // the whole title or, if too long, a smaller one or one cut after a word ("Demi-équivalen" before)
  const title = fitTitle(el.title ?? "Fiche", fw - 24, 24, 19, c.font);
  const folded = (
    <g data-note={el.id} transform={`rotate(-3 ${fx + fw / 2} ${fy + fh / 2})`} style={{ cursor: "pointer" }} onClick={() => onToggle?.(el.id)} opacity={e.draw}>
      <rect x={fx} y={fy} width={fw} height={fh} rx={4} fill={paper} stroke={dark ? "#B8AE84" : "#E3D38A"} />
      <rect x={fx + fw / 2 - 22} y={fy - 6} width={44} height={14} fill={BRAND} opacity={0.35} />
      <text x={fx + 12} y={fy + 46} fontFamily={`"${c.font.family}"`} fontSize={title.px} fill={ink} data-note-title={title.text}>
        {title.text}
      </text>
    </g>
  );
  if (!open) return folded;
  const [ux, uy, uw, uh] = lay.unfolded;
  const pad = 24;
  return (
    <g>
      {folded}
      <g data-note-open={el.id} transform={`rotate(-1.5 ${ux + uw / 2} ${uy + uh / 2})`} style={{ cursor: "pointer" }} onClick={() => onToggle?.(el.id)}>
        <rect x={ux + 6} y={uy + 8} width={uw} height={uh} rx={6} fill="#000" opacity={0.12} />
        <rect x={ux} y={uy} width={uw} height={uh} rx={6} fill={paper} stroke={dark ? "#B8AE84" : "#E3D38A"} />
        <Ruled lay={lay} dark={dark} />
        <rect x={ux + uw / 2 - 40} y={uy - 10} width={80} height={22} fill={BRAND} opacity={0.35} />
        {lay.title && <Rows id={`${el.id}-t`} rows={linesRows(lay.title.lines, ux + pad, uy + lay.title.y, lay.title.px)} p={1} c={c} color={ink} tip={false} />}
        {lay.lines.map((l, i) => <Rows key={i} id={`${el.id}-l${i}`} rows={linesRows(l.lines, ux + pad, uy + l.y, lay.px)} p={1} c={c} color={ink} tip={false} />)}
        {lay.sketch && (
          <g transform={`translate(${ux + lay.sketch[0]} ${uy + lay.sketch[1]})`}>
            {(el.sketch ?? []).map((s) => {
              let parts: Part[] = [];
              try {
                parts = shapeParts(s as Element, c.env, () => undefined);
              } catch {
                parts = [];
              }
              return <Parts key={s.id} parts={parts} p={1} fade c={dark ? { ...c, theme: "light" } : c} tip={false} />;
            })}
          </g>
        )}
      </g>
    </g>
  );
}

/** A sticky note laid out in the notebook (cahier): the sheet itself, in place, never folded. */
function NoteSheet({ e, el, lay, c, paper, ink, dark }: { e: ElState; el: Note; lay: NoteLayout; c: Ctx; paper: string; ink: string; dark: boolean }) {
  const [ux, uy, uw, uh] = lay.unfolded;
  const pad = 24;
  return (
    <g data-note={el.id} data-note-open={el.id} opacity={e.draw}>
      <rect x={ux + 4} y={uy + 6} width={uw} height={uh} rx={6} fill="#000" opacity={0.1} />
      <rect x={ux} y={uy} width={uw} height={uh} rx={6} fill={paper} stroke={dark ? "#B8AE84" : "#E3D38A"} />
      <Ruled lay={lay} dark={dark} />
      <rect x={ux + uw / 2 - 40} y={uy - 10} width={80} height={22} fill={BRAND} opacity={0.35} />
      {lay.title && <Rows id={`${el.id}-t`} rows={linesRows(lay.title.lines, ux + pad, uy + lay.title.y, lay.title.px)} p={1} c={c} color={ink} tip={false} />}
      {lay.lines.map((l, i) => <Rows key={i} id={`${el.id}-l${i}`} rows={linesRows(l.lines, ux + pad, uy + l.y, lay.px)} p={1} c={c} color={ink} tip={false} />)}
      {lay.sketch && (
        <g transform={`translate(${ux + lay.sketch[0]} ${uy + lay.sketch[1]})`}>
          {(el.sketch ?? []).map((s) => {
            let parts: Part[] = [];
            try {
              parts = shapeParts(s as Element, c.env, () => undefined);
            } catch {
              parts = [];
            }
            return <Parts key={s.id} parts={parts} p={1} fade c={dark ? { ...c, theme: "light" } : c} tip={false} />;
          })}
        </g>
      )}
    </g>
  );
}

/** Reserved place of a figure not generated yet (S08e): the notebook does not move when it
 * comes, its box is already there. */
function PendingFigure({ id, box, dark }: { id: string; box: Box; dark: boolean }) {
  const [x, y, w, h] = box;
  const colors = ["#0E8C96", "#E07A2E", "#8E44AD"];
  return (
    <g data-pending-figure={id} pointerEvents="none">
      <rect x={x + 4} y={y + 4} width={w - 8} height={h - 8} rx={16} fill={dark ? "#243038" : "#EEF5F5"}
        stroke={BRAND} strokeOpacity={0.45} strokeWidth={2} strokeDasharray="10 10" />
      <text x={x + w / 2} y={y + h / 2 - 8} textAnchor="middle" fontFamily='"Griboard Lexend", system-ui' fontSize={26}
        fill={dark ? "#B9C3C6" : "#4C5A5D"}>Gribou dessine…</text>
      {colors.map((col, i) => (
        <circle key={col} className="pending-dot" cx={x + w / 2 - 28 + i * 28} cy={y + h / 2 + 30} r={7} fill={col}
          style={{ animationDelay: `${i * 0.18}s` }} />
      ))}
    </g>
  );
}

/** Frame around a whole block of the notebook, on hover (S08e). A1: the block clicked (or
 * chosen with Enter / Space) is circled in dots, its small menu above it. */
const BAR_W = 520; // C1: room for the three dark pills at 13 px on screen
const BAR_H = 48;

function BlockFrame({ block, onAction, selected, focusFirst, at }: { block: Block; onAction?: (block: string, action: BlockActionName) => void; selected?: boolean; focusFirst?: boolean; at?: readonly [number, number] }) {
  const [x, y, w, h] = block.box;
  const pad = 8;
  // R23: the menu's place (menuSpot), else above the element as before
  const [mx, my] = at ?? [x - pad, y - pad - BAR_H - 6];
  return (
    <g data-block-frame={block.id} data-block-kind={block.kind} data-selected={selected ? "1" : undefined} pointerEvents="none">
      {onAction ? (
        // S13b, A1: the menu of the element clicked, over its frame
        <foreignObject data-block-bar={block.id} x={mx} y={my} width={BAR_W} height={BAR_H} pointerEvents="auto">
          <div className="block-bar" role="menu" aria-label="Que veux-tu sur ce passage ?">
            {BLOCK_ACTIONS.map((a, i) => (
              <button key={a.action} type="button" role="menuitem" data-block-action={a.action} data-visite={a.action === "expliquer" ? "detail" : undefined}
                autoFocus={focusFirst && i === 0}
                onPointerDown={(ev) => ev.stopPropagation()} onPointerUp={(ev) => ev.stopPropagation()}
                onClick={(ev) => { ev.stopPropagation(); onAction(block.id, a.action); }}>{a.label}</button>
            ))}
          </div>
        </foreignObject>
      ) : (
        <rect data-block-bar={block.id} x={x - pad} y={y - pad - 48} width={Math.min(360, w + 2 * pad)} height={40} fill="none" />
      )}
      <rect x={x - pad} y={y - pad} width={w + 2 * pad} height={h + 2 * pad} rx={10} fill="none"
        stroke={BRAND} strokeWidth={selected ? 2.5 : 1.5} strokeDasharray={selected ? "3 7" : "6 6"} strokeLinecap="round"
        strokeOpacity={selected ? 1 : 0.55} />
    </g>
  );
}

/** S13b: a dashed line from a mini-step (its first element) to the block it is about. */
function BlockLinks({ links, blocks, drawn, at }: {
  links: Readonly<Record<string, string>>; blocks: Block[]; drawn: ReadonlySet<string>; at: (b: Block) => Box;
}) {
  const byId = new Map(blocks.map((b) => [b.id, b]));
  const lines = Object.entries(links).flatMap(([from, to]) => {
    const a = byId.get(from);
    const b = byId.get(to);
    if (!a || !b || !drawn.has(from) || !drawn.has(to)) return [];
    const [ax, ay, , ah] = at(a);
    const [bx, by, , bh] = at(b);
    const x = Math.min(ax, bx) - 24;
    const d = `M${ax - 6} ${ay + ah / 2} C${x} ${ay + ah / 2} ${x} ${by + bh / 2} ${bx - 6} ${by + bh / 2}`;
    return [<path key={from} data-link={`${from}:${to}`} d={d} fill="none" stroke={BRAND} strokeWidth={2} strokeDasharray="5 6" strokeOpacity={0.7} />];
  });
  return <g pointerEvents="none">{lines}</g>;
}

/** Around the notebook (cahier), seen when the student zooms out or pulls past an edge. */
const OUTSIDE_BG = { light: "#E9E4D8", dark: "#15191E" };
const NO_MOVE: Readonly<Record<string, FigureMove>> = {};
const TEXT_TYPES = new Set(["text", "math", "list"]);

/** Vertical extent of an element on the notebook (cahier), to skip what the camera does not
 * show; null: always drawn. */
function extentOf(e: ElState, layout: Layout, moves: Readonly<Record<string, FigureMove>> = {}): [number, number] | null {
  const lay = layout.els[e.id] as (ElLayout & { box?: Box; unfolded?: Box }) | undefined;
  const fig = (e.el as { in?: string | null }).in;
  const box = fig ? (layout.els[fig] as FigureLayout | undefined)?.box : lay?.kind === "note" ? lay.unfolded : lay?.box;
  if (!box) return null;
  const b = fig || lay?.kind === "figure" ? movedBox(box, moves[fig ?? e.id]) : box;
  return [b[1], b[1] + b[3]];
}

/** A figure's move (S08f glide, S08f2 row): one CSS transition of its whole group, drawings and
 * labels; in a row its local frame is reduced (scale), nothing is redrawn. */
function glideStyle(box: Box | undefined, m: FigureMove | undefined, reduced?: boolean): CSSProperties {
  const [tx, ty, s] = box ? moveOffset(box, m) : [0, 0, 1];
  return {
    transform: `translate(${tx}px, ${ty}px) scale(${s})`,
    transformOrigin: "0 0",
    transformBox: "view-box",
    transition: `transform ${reduced ? 0.25 : GLIDE_S}s ease-in-out`,
  };
}

function FigureFrame({ box }: { box: Box }) {
  return <rect data-figure-frame="" x={box[0]} y={box[1]} width={box[2]} height={box[3]} fill="none" stroke="#9aa" strokeDasharray="3 4" strokeWidth={1} />;
}

// --- Board ----------------------------------------------------------------------------------

// fields that may hold an expression (Num); strings elsewhere are texts, colors, ids...
const BOUND = new Set(["x", "y", "x1", "y1", "x2", "y2", "w", "h", "r", "cx", "cy", "rx", "ry", "dx", "dy", "rotate", "scale", "fn", "px", "py", "points", "domain"]);

interface Dep {
  names: string[]; // names whose values a drawing depends on
  live: string[]; // texts with {{...}}: their filled value is the signature
}

function addNames(out: Set<string>, expr: string): void {
  try {
    namesOf(expr).forEach((n) => out.add(n));
  } catch {
    /* reported by the validator */
  }
}

/** Names and live texts an element depends on (bound fields, {{...}} values). */
function depsOf(el: Element | Question): Dep {
  const names = new Set<string>();
  const live: string[] = [];
  const walk = (x: unknown, bound: boolean): void => {
    if (typeof x === "string") {
      // a live value: its formatted text is the signature (not the raw values)
      if (/\{\{[^{}]+?\}\}/.test(x)) live.push(x);
      else if (bound) addNames(names, x);
    } else if (Array.isArray(x)) x.forEach((y) => walk(y, bound));
    else if (x && typeof x === "object")
      for (const [k, v] of Object.entries(x)) walk(v, bound || BOUND.has(k));
  };
  walk(el, false);
  return { names: [...names].sort(), live };
}

/** What an element looks like at these values: same signature, no re-render. */
function signature(dep: Dep, env: Env, lang: string): string {
  const live = dep.live.map((x) => fillLive(x, env, lang)).join("\u0001");
  const vals = dep.names.map((n) => (n in env ? String(env[n]) : "")).join(",");
  return `${live}|${vals}`;
}

interface NodeProps extends BodyProps {
  move: [number, number];
}

interface BodyProps {
  e: ElState;
  lay: ElLayout | undefined;
  c: Ctx; // stable between frames (the values come in `env`)
  env: Env;
  sig: string;
  tip: boolean;
  shift?: [number, number];
  dev?: boolean;
  open: boolean;
  result?: ChoiceResult;
  mark?: AnswerMark; // R43
  handlers: { current: Pick<BoardProps, "onToggleNote" | "onChoice"> };
  axesOf: (id: string) => Axes | undefined;
}

const same2 = (a?: [number, number], b?: [number, number]) =>
  (a?.[0] ?? 0) === (b?.[0] ?? 0) && (a?.[1] ?? 0) === (b?.[1] ?? 0);

function equalBody(a: BodyProps, b: BodyProps): boolean {
  const x = a.e;
  const y = b.e;
  return (
    x.id === y.id && x.draw === y.draw && x.erase === y.erase && x.fade === y.fade && x.strike === y.strike && x.itemStrike?.p === y.itemStrike?.p &&
    x.aside?.ranks?.join() === y.aside?.ranks?.join() &&
    (x.hl?.p ?? -1) === (y.hl?.p ?? -1) && (x.hl?.color ?? null) === (y.hl?.color ?? null) &&
    x.aside?.current === y.aside?.current && x.aside?.p === y.aside?.p && x.aside?.ended === y.aside?.ended &&
    a.lay === b.lay && a.c === b.c && a.sig === b.sig && a.tip === b.tip && same2(a.shift, b.shift) &&
    a.dev === b.dev && a.open === b.open && a.result === b.result && a.mark === b.mark
  );
}

/** One element of the board. A text that follows a moving element is only translated (one
 * SVG attribute); its content is re-rendered when what it shows changes (S05). */
const ElNode = memo(
  function ElNode({ move, ...body }: NodeProps) {
    const moved = move[0] !== 0 || move[1] !== 0;
    return (
      <g opacity={1 - body.e.erase} transform={moved ? `translate(${move[0]} ${move[1]})` : undefined}>
        <ElBody {...body} />
      </g>
    );
  },
  (a, b) => same2(a.move, b.move) && equalBody(a, b),
);

/** Content of an element, re-rendered only when what it shows changes: its progress, the
 * values its drawing depends on, its formatted live values. */
const ElBody = memo(function ElBody(props: BodyProps) {
  const { e, lay, env, tip, dev, shift } = props;
  const c = { ...props.c, env };
  let node: ReactNode = null;
  if (e.isAsk) {
    const stepId = e.id.slice(4);
    node = lay && (
      <AskEl e={e} lay={lay as AskLayout} c={c} stepId={stepId} result={props.result} mark={props.mark} shift={shift} dev={dev}
        onChoice={(s, i) => props.handlers.current.onChoice?.(s, i)} />
    );
  } else {
    const el = e.el as Element;
    if (el.type === "text" || el.type === "list") node = lay && <TextEl e={e} lay={lay as TextLayout} c={c} tip={tip} shift={shift} dev={dev} />;
    else if (el.type === "math") node = lay && <MathEl e={e} el={el} lay={lay as MathLayout} c={c} tip={tip} shift={shift} dev={dev} />;
    else if (el.type === "note")
      node = lay && <NoteEl e={e} el={el} lay={lay as NoteLayout} c={c} open={props.open} onToggle={(id) => props.handlers.current.onToggleNote?.(id)} />;
    else if (el.type === "axes") node = lay && <AxesEl e={e} el={el} lay={lay as AxesLayout} c={c} />;
    else if (el.type === "figure") node = dev && lay ? <FigureFrame box={(lay as FigureLayout).box} /> : null;
    else {
      let parts: Part[] = [];
      try {
        parts = shapeParts(el, env, props.axesOf);
      } catch {
        parts = [];
      }
      node = (
        <g data-el={el.id}>
          <defs>{clipDefs(parts)}</defs>
          <Parts parts={parts} p={e.draw} fade={e.fade} c={c} tip={tip} />
        </g>
      );
    }
  }
  return node;
}, equalBody);

const TEXTS = new Set(["text", "math", "list"]);

/** Formulas of a scenario without live values (displayed ones and inline $...$), to convert
 * ahead of time. */
function formulasOf(scenario: Scenario, byId: Map<string, Element>): { tex: string; display: boolean }[] {
  const lang = scenario.header.lang;
  const out: { tex: string; display: boolean }[] = [];
  const inline = (x: unknown) => {
    if (typeof x !== "string" || x.includes("{{")) return;
    for (const r of splitRuns(x, {}, lang)) if (r.kind === "tex") out.push({ tex: r.text, display: false });
  };
  for (const el of byId.values()) {
    if (el.type === "math" && !el.tex.includes("{{")) out.push({ tex: texLive(el.tex, {}, lang), display: true });
    if (el.type === "text") inline(el.text);
    if (el.type === "list") el.items.forEach(inline);
    if (el.type === "axes") [el.xlabel, el.ylabel].forEach(inline);
  }
  for (const s of scenario.steps)
    if (s.question) {
      inline(s.question.ask);
      (s.question.choices ?? []).forEach(inline);
    }
  return out;
}

/** How far each text placed near an element moves to follow it: as much as the side of the
 * element's geometry it faces moves, from the values its box was computed with (S05). */
export function movesOf(
  els: ElState[],
  layout: Layout,
  byId: Map<string, Element>,
  header: Scenario["header"],
  env: Env,
  axesOf: (id: string) => Axes | undefined,
  baseEnvs: Map<string, Env>,
): Record<string, [number, number]> {
  const out: Record<string, [number, number]> = {};
  const moveOf = (id: string, depth: number): [number, number] => {
    if (id in out) return out[id];
    const near = (layout.els[id] as { near?: { id: string; side: string; vars?: Env } } | undefined)?.near;
    let m: [number, number] = [0, 0];
    const anchor = near ? byId.get(near.id) : undefined;
    if (near?.vars && anchor && depth < 8) {
      if (TEXTS.has(anchor.type)) m = moveOf(near.id, depth + 1);
      else {
        let base = baseEnvs.get(id);
        if (!base) {
          base = headerEnv(header, near.vars);
          baseEnvs.set(id, base);
        }
        try {
          const b0 = inkBounds(anchor, base, axesOf);
          const b1 = inkBounds(anchor, env, axesOf);
          if (b0 && b1) {
            const p0 = sidePoint(b0, near.side);
            const p1 = sidePoint(b1, near.side);
            m = [Math.round((p1[0] - p0[0]) * 100) / 100, Math.round((p1[1] - p0[1]) * 100) / 100];
          }
        } catch {
          m = [0, 0];
        }
      }
    }
    out[id] = m;
    return m;
  };
  for (const e of els) if (!e.isAsk) moveOf(e.id, 0);
  return out;
}

export function Board(props: BoardProps) {
  const { prepared, state, theme, font, dev, openNotes, shifts } = props;
  const rough = props.rough ?? 1;
  const scenario = prepared.scenario;
  const layout = prepared.layout!;
  const svgRef = useRef<SVGSVGElement>(null);
  const rootRef = useRef<SVGGElement>(null);
  const tipRef = useRef<SVGGElement>(null);
  const byId = useMemo(() => indexElements(scenario), [scenario]);
  const deps = useMemo(() => {
    const m = new Map<string, Dep>();
    for (const [id, el] of byId) m.set(id, depsOf(el));
    for (const s of scenario.steps) if (s.question) m.set(`ask:${s.id}`, depsOf(s.question));
    return m;
  }, [byId, scenario]);
  const baseEnvs = useMemo(() => (scenario ? new Map<string, Env>() : new Map<string, Env>()), [scenario]);
  const lang = scenario.header.lang;
  const c = useMemo<Ctx>(
    () => ({ theme, font, env: {}, lang, dark: prepared.dark, byId, metrics: prepared.metrics, rough, inks: props.inks }),
    [theme, font, lang, prepared.dark, byId, prepared.metrics, rough, props.inks],
  );
  const axesOf = useCallback((id: string) => byId.get(id) as Axes | undefined, [byId]);
  useEffect(() => prewarm(formulasOf(scenario, byId), font.key), [scenario, byId, font.key]);
  const handlers = useRef<Pick<BoardProps, "onToggleNote" | "onChoice">>({});
  useLayoutEffect(() => {
    handlers.current = { onToggleNote: props.onToggleNote, onChoice: props.onChoice };
  });
  const cahier = layout.cahier;
  const cam = props.camera;
  const pending = props.pendingFigures;
  const figureMoves = props.figureMoves ?? NO_MOVE;
  // figures that waited for their content: their drawings fade in when they come
  const [waited, setWaited] = useState<ReadonlySet<string>>(() => new Set());
  if (pending && [...pending].some((f) => !waited.has(f))) setWaited(new Set([...waited, ...pending]));
  const range = cam?.range;
  const shownEls = state.els.filter((e) => {
    const fig = (e.el as { in?: string | null }).in;
    if (fig && pending?.has(fig)) return false;
    if (!range || e.isAsk || (e.draw > 0 && e.draw < 1)) return true;
    const ext = extentOf(e, layout, figureMoves);
    return !ext || (ext[1] >= range[0] && ext[0] <= range[1]);
  });
  const active = shownEls.find((e) => e.draw > 0 && e.draw < 1 && !e.fade && !e.isAsk);
  const moves = movesOf(shownEls, layout, byId, scenario.header, state.env, axesOf, baseEnvs);

  // SN3: an annotation (`annotate`) points at its target with a small arrow, traced as the
  // end of its text is written; it leaves with its text or with its target
  const arrows = shownEls.map((e) => {
    const aim = e.isAsk ? null : (e.el as { points_to?: string | null }).points_to;
    const lay = layout.els[e.id] as { box: Box; near?: { id: string; side: string; gap: number } } | undefined;
    const target = aim ? shownEls.find((t) => t.id === aim) : undefined;
    const own = aim ? (layout.els[aim] as { box?: Box } | undefined)?.box : undefined;
    // M4: a label moved away from a drawing by the code points at the side of its anchor
    const edge = !own && lay?.near && lay.near.id === aim ? nearEdge(lay.box, lay.near.side, lay.near.gap) : undefined;
    const to = own ?? edge;
    if (!aim || !lay || !target || !to || (lay.near?.gap ?? 0) < ANNOTATE_GAP || e.draw < 0.7) return null;
    const move = (b: Box, id: string): Box => [b[0] + (shifts[id]?.[0] ?? 0) + (moves[id]?.[0] ?? 0), b[1] + (shifts[id]?.[1] ?? 0) + (moves[id]?.[1] ?? 0), b[2], b[3]];
    const d = annotationArrow(move(lay.box, e.id), move(to, own ? aim : e.id), markSeed(e.id));
    if (!d) return null;
    const p = Math.min(1, (e.draw - 0.7) / 0.3);
    return (
      <g key={`arrow-${e.id}`} data-annotation-arrow={aim} pointerEvents="none" opacity={(1 - e.erase) * (1 - target.erase)}
        stroke={(e.el as { color?: string | null }).color ?? MARK_INK[theme]} strokeWidth={2.4} strokeLinecap="round" strokeLinejoin="round" fill="none">
        <path d={d.shaft} pathLength={1} strokeDasharray="1 1" strokeDashoffset={1 - p} />
        {p >= 1 && <path d={d.head} />}
      </g>
    );
  });

  const body = shownEls.map((e) => {
    const dep = deps.get(e.id) ?? { names: [], live: [] };
    const stepId = e.isAsk ? e.id.slice(4) : "";
    const node = (
      <ElNode key={e.id} e={e} lay={layout.els[e.id]} c={c} env={state.env} sig={signature(dep, state.env, lang)}
        tip={e === active} shift={shifts[e.id]} move={moves[e.id] ?? [0, 0]} dev={dev} open={openNotes.has(e.id)}
        result={e.isAsk ? props.choices?.[stepId] : undefined} mark={e.isAsk ? props.marks?.[stepId] : undefined} handlers={handlers} axesOf={axesOf} />
    );
    const el = e.el as Element;
    const fig = (el as { in?: string | null }).in;
    if (fig && !e.isAsk && !TEXT_TYPES.has(el.type)) {
      // a drawing of a figure keeps the figure's local frame
      const figLay = layout.els[fig] as FigureLayout | undefined;
      const box = figLay?.box;
      if (box) {
        const [ox, oy] = figLay.origin ?? box; // S08o: the local origin moved in the figure
        return {
          node: (
            <g key={e.id} data-in={fig} style={cahier ? glideStyle(box, figureMoves[fig], props.reduced) : undefined}>
              <g transform={`translate(${ox} ${oy})`} className={waited.has(fig) ? "figure-arrive" : undefined}>
                {node}
              </g>
            </g>
          ),
          note: false,
        };
      }
    }
    if (fig && cahier && !e.isAsk) {
      // a label of a figure (notebook coordinates) glides with it
      const box = (layout.els[fig] as FigureLayout | undefined)?.box;
      return { node: <g key={e.id} data-in={fig} style={glideStyle(box, figureMoves[fig], props.reduced)}>{node}</g>, note: false };
    }
    // notes are drawn last (over the board), except in the notebook where they have their place
    return { node, note: el.type === "note" && !cahier };
  });

  // Felt-pen marks (S08g): the fluo under the texts, the other marks over them; a mark of a
  // figure glides with it (its drawings in the local frame, its texts in notebook coordinates)
  const markPiecesOf = new Map<string, Box[]>();
  for (const m of state.marks) {
    const ml = layout.marks?.[m.key];
    if (!ml || !shownEls.some((e) => e.id === m.target)) continue;
    markPiecesOf.set(m.key, markPieces(m, ml, layout.els[m.target], byId.get(m.target), c, shifts[m.target], moves[m.target]));
  }
  // S13f: two loops on the board never touch (tighter loops where they would)
  const loopOwners: [string, number][] = [];
  const loopList: Box[] = [];
  for (const m of state.marks) {
    const pc = markPiecesOf.get(m.key);
    if (m.act.do !== "circle" || !pc?.length) continue;
    loopBoxes(m, pc).forEach((b, i) => {
      loopOwners.push([m.key, i]);
      loopList.push(b);
    });
  }
  const loopLevels: Record<string, number[]> = {};
  // a board of pages ends at its edges; the notebook has paper all round (S11h)
  fitLoops(loopList, cahier ? undefined : [0, 0, 1600, 900]).forEach((lv, j) => {
    const [key, i] = loopOwners[j];
    (loopLevels[key] ??= [])[i] = lv;
  });
  const markNodes = (fluo: boolean) =>
    state.marks.filter((m) => (m.act.do === "mark") === fluo).map((m) => {
      const ml = layout.marks?.[m.key];
      const target = shownEls.find((e) => e.id === m.target);
      const pieces = markPiecesOf.get(m.key);
      if (!ml || !target || !pieces) return null;
      const lay = layout.els[m.target];
      // a line of text has room under its letters; an ink box (formula, drawing) is tight
      const tight = !(ml.spans && (lay?.kind === "text" || lay?.kind === "list"));
      const shape = <MarkShape key={m.key} m={m} pieces={pieces} theme={theme} opacity={1 - target.erase} tight={tight} levels={loopLevels[m.key]} />;
      const fig = ml.in;
      const figLay = fig ? (layout.els[fig] as FigureLayout | undefined) : undefined;
      const box = figLay?.box;
      if (!fig || !box) return shape;
      const textual = lay?.kind === "text" || lay?.kind === "list" || lay?.kind === "math";
      const [ox, oy] = figLay.origin ?? box;
      return (
        <g key={m.key} data-in={fig} style={cahier ? glideStyle(box, figureMoves[fig], props.reduced) : undefined}>
          {textual ? shape : <g transform={`translate(${ox} ${oy})`}>{shape}</g>}
        </g>
      );
    });

  // Frame of a block on hover (mouse) or touch (cahier); a figure's frame is where it is now
  // (the API gives its last place).
  const shifted = (id: string, last: Box): Box => {
    const box = (layout.els[id] as FigureLayout | undefined)?.box ?? last;
    return movedBox(box, figureMoves[id]);
  };
  const [hovered, setHovered] = useState<string | null>(null);
  // S13b: a long press (phone) shows the frame and its bar; a move cancels it
  const press = useRef<{ timer: number; x: number; y: number } | null>(null);
  const cancelPress = () => {
    if (press.current) window.clearTimeout(press.current.timer);
    press.current = null;
  };
  const drawnIds = useMemo(() => new Set(state.els.filter((e) => e.draw > 0).map((e) => e.id)), [state.els]);
  const menuRef = useRef<string | null>(null);
  // R23: where the menu of the element clicked goes (never over it nor over another element)
  const [menuAt, setMenuAt] = useState<{ id: string; x: number; y: number; w: number } | null>(null);
  const menuAtRef = useRef(menuAt);
  useEffect(() => {
    menuAtRef.current = menuAt;
  });
  // R27: the answer zone under the mouse (its cross shows)
  const [hoverZone, setHoverZone] = useState<string | null>(null);
  const zoneAt = (ev: { clientX: number; clientY: number }): string | null => {
    const m = svgRef.current?.getScreenCTM();
    if (!m || !cahier?.annexes?.length) return null;
    const pt = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(m.inverse());
    const a = cahier.annexes.find(({ box: [x, y, w, h] }) => !onOldPage([x, y, w, h]) && pt.x >= x - 8 && pt.x <= x + w && pt.y >= y && pt.y <= y + h);
    return a?.step ?? null;
  };
  const blockAt = (ev: { clientX: number; clientY: number }): string | null => {
    const svg = svgRef.current;
    const m = svg?.getScreenCTM();
    if (!svg || !m || !cahier) return null;
    const pt = new DOMPoint(ev.clientX, ev.clientY).matrixTransform(m.inverse());
    const pad = 8;
    const open = menuRef.current; // A1: over the menu of the element clicked: that element
    const shown = open ? cahier.blocks.find((b) => b.id === open) : undefined;
    if (shown && props.onBlockAction) {
      const [bx, by] = shown.kind === "figure" ? shifted(shown.id, shown.box) : shown.box;
      const spot = menuAtRef.current;
      const [mx, my] = spot && spot.id === shown.id ? [spot.x, spot.y] : [bx - pad, by - pad - BAR_H - 6];
      if (pt.x >= mx && pt.x <= mx + (spot?.w ?? BAR_W) && pt.y >= my && pt.y <= my + BAR_H) return shown.id;
    }
    for (let i = cahier.blocks.length - 1; i >= 0; i--) {
      const b = cahier.blocks[i];
      if (!drawnIds.has(b.id)) continue;
      const [x, y, w, h] = b.kind === "figure" ? shifted(b.id, b.box) : b.box;
      if (pt.x >= x - pad && pt.x <= x + w + pad && pt.y >= y - pad && pt.y <= y + h + pad) return b.id;
    }
    return null;
  };
  // SG2: the guided tour shows the bar of the last block written (it stays while it is shown)
  const [pinned, setPinned] = useState<string | null>(null);
  const lastBlock = useRef<string | null>(null);
  const lastId = cahier?.blocks.filter((b) => drawnIds.has(b.id) && b.kind !== "figure").at(-1)?.id ?? null;
  useEffect(() => {
    lastBlock.current = lastId;
  }, [lastId]);
  useEffect(() => onVisiteOpen((what, open) => what === "bloc" && setPinned(open ? lastBlock.current : null)), []);
  // A1: the element clicked (or chosen from the keyboard): circled in dots with its menu, until
  // an action, Escape, a click elsewhere or the menu not allowed any more (« À toi », an answer)
  const [selected, setSelected] = useState<{ id: string; keyboard: boolean } | null>(null);
  const onBlockAction = props.onBlockAction;
  // R26: the student moves or zooms the board (drag, wheel, « − / + », « Vue d'ensemble »): the
  // menu closes (a new click opens it again where it belongs)
  const studentMove = cam?.onStudentMove;
  useEffect(() => studentMove?.(() => setSelected(null)), [studentMove]);
  const picked =onBlockAction && selected && drawnIds.has(selected.id) ? selected.id : null;
  useEffect(() => {
    if (!picked) return;
    const key = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.stopPropagation();
      e.preventDefault();
      const back = svgRef.current?.querySelector<SVGElement>(`[data-block-key="${CSS.escape(picked)}"]`);
      setSelected(null);
      back?.focus();
    };
    document.addEventListener("keydown", key, true);
    return () => document.removeEventListener("keydown", key, true);
  }, [picked]);
  const placed = (b: Block): Block => (b.kind === "figure" ? { ...b, box: shifted(b.id, b.box) } : b);
  const menuId = pinned ?? picked;
  const menuFound = cahier && menuId && drawnIds.has(menuId) ? cahier.blocks.find((b) => b.id === menuId) : undefined;
  const menuBlock = menuFound ? placed(menuFound) : undefined;
  useEffect(() => {
    menuRef.current = menuBlock && onBlockAction ? menuBlock.id : null;
  });
  // R23: the element clicked seen whole (the view moves when it lies under a control or past
  // the screen), then its menu where it covers nothing (above, below, at a side)
  const menuKey = menuBlock && onBlockAction ? `${menuBlock.id}:${menuBlock.box.join(",")}` : "";
  useLayoutEffect(() => {
    const svg = svgRef.current;
    if (!menuKey || !svg || !menuBlock) {
      if (!menuKey) setMenuAt(null); // eslint-disable-line react-hooks/set-state-in-effect -- measured from the DOM
      return;
    }
    const m = svg.getScreenCTM();
    if (!m) return;
    const inv = m.inverse();
    const toBoard = (r: { left: number; top: number; right: number; bottom: number }): Box => {
      const a = new DOMPoint(r.left, r.top).matrixTransform(inv);
      const b = new DOMPoint(r.right, r.bottom).matrixTransform(inv);
      return [a.x, a.y, b.x - a.x, b.y - a.y];
    };
    const sr = svg.getBoundingClientRect();
    const screenBox = toBoard({
      left: Math.max(0, sr.left), top: Math.max(0, sr.top),
      right: Math.min(window.innerWidth, sr.right), bottom: Math.min(window.innerHeight, sr.bottom),
    });
    const covers = [...document.querySelectorAll<HTMLElement>("[data-cover]")]
      .filter((el) => !el.closest("[hidden]"))
      .map((el) => el.getBoundingClientRect())
      .filter((r) => r.width > 0 && r.height > 0)
      .map(toBoard);
    const pad = 8;
    const [x, y, w, h] = menuBlock.box;
    const frame: Box = [x - pad, y - pad, w + 2 * pad, h + 2 * pad];
    const bar = svg.querySelector<HTMLElement>(`[data-block-bar="${CSS.escape(menuBlock.id)}"] .block-bar`);
    const last = bar?.lastElementChild as HTMLElement | null;
    const bw = last ? Math.min(BAR_W, last.offsetLeft + last.offsetWidth + 2) : BAR_W;
    // this render's values (the effect runs again only for another element: its key)
    const blocks = cahier ? cahier.blocks.filter((b) => drawnIds.has(b.id)).map(placed) : [];
    const camNow = cam;
    const chosen = picked;
    const others = blocks.filter((b) => b.id !== menuBlock.id).map((b) => [b.box[0] - 4, b.box[1] - 4, b.box[2] + 8, b.box[3] + 8] as Box);
    const moved = (b: Box, d: readonly [number, number]): Box => [b[0] + d[0], b[1] + d[1], b[2], b[3]];
    const place = (d: readonly [number, number]) =>
      menuPlace(frame, [bw, BAR_H], [...others, ...covers.map((c) => moved(c, d))], moved(screenBox, d));
    let d: [number, number] = [0, 0];
    if (camNow && chosen === menuBlock.id) {
      // the element whole first; then, when its menu finds no free place, the menu below it too
      d = revealShift(frame, screenBox, covers);
      if (!place(d).free) {
        const withMenu: Box = [frame[0], frame[1], frame[2], frame[3] + MENU_GAP + BAR_H];
        const d2 = revealShift(withMenu, screenBox, covers);
        if (place(d2).free) d = d2;
      }
      if (d[0] || d[1]) {
        // `look`, not `stepBy`: at the start of a lesson the notebook is short and a view kept
        // inside it cannot go down far enough (the student's next move brings it back inside)
        const v = camNow.aim();
        camNow.look([v[0] + d[0], v[1] + d[1], v[2], v[3]]);
      }
    }
    const { at } = place(d);
    setMenuAt({ id: menuBlock.id, x: at[0], y: at[1], w: bw });
    // eslint-disable-next-line react-hooks/exhaustive-deps -- once per element shown (its key)
  }, [menuKey]);
  const found = cahier && hovered && hovered !== menuId && drawnIds.has(hovered) ? cahier.blocks.find((b) => b.id === hovered) : undefined;
  const hoverBlock = found ? placed(found) : undefined;
  const act = onBlockAction ? (block: string, action: BlockActionName) => {
    setSelected(null);
    onBlockAction(block, action);
  } : undefined;
  const attach = cam?.attach;
  const setSvg = useCallback(
    (svg: SVGSVGElement | null) => {
      svgRef.current = svg;
      attach?.(svg);
    },
    [attach],
  );

  // Pen tip: follows the end of the text being revealed or of the stroke being traced.
  // SN2: between two writings it glides to the next place (short, bounded, never delaying
  // the writing), rests a moment after its last stroke, and taps an element already written
  // when the voice talks about it (highlight, « montrer »). No glide with reduced motion.
  const pen = useRef<{ at: Pt | null; to: Pt; from: Pt; start: number; ms: number; raf: number; rest: number; tap: string; board: number }>(
    { at: null, to: [0, 0], from: [0, 0], start: 0, ms: 0, raf: 0, rest: 0, tap: "", board: -1 },
  );
  const reducedMotion = !!props.reduced;
  useLayoutEffect(() => {
    const tipEl = tipRef.current;
    const svg = svgRef.current;
    const root = rootRef.current;
    if (!tipEl || !svg || !root) return;
    const st = pen.current;
    if (st.board !== state.board) {
      st.board = state.board;
      st.at = null; // another board: no glide from the old one
    }
    const writing = svg.querySelector<SVGGraphicsElement>("[data-tip]");
    const tapped = writing ? null : svg.querySelector<SVGGraphicsElement>("[data-tap], [data-pointed]");
    const marker = writing ?? tapped;
    if (!marker) {
      st.tap = "";
      // rests where it stopped, then goes away
      if (st.at && !st.rest) {
        st.rest = window.setTimeout(() => {
          st.rest = 0;
          tipEl.setAttribute("visibility", "hidden");
        }, PEN_REST_MS);
      } else if (!st.at) tipEl.setAttribute("visibility", "hidden");
      return;
    }
    window.clearTimeout(st.rest);
    st.rest = 0;
    let x = 0;
    let y = 0;
    {
      // in board coordinates (the marker may sit in a translated or transformed group)
      let pt: DOMPoint;
      if (tapped) {
        const b = typeof tapped.getBBox === "function" ? tapped.getBBox() : { x: 0, y: 0, width: 0, height: 0 };
        pt = new DOMPoint(b.x + Math.min(b.width, 28), b.y + b.height * 0.75);
      } else if (marker.getAttribute("data-tip") === "point") {
        pt = new DOMPoint(Number(marker.getAttribute("cx")), Number(marker.getAttribute("cy")));
      } else {
        const path = marker as SVGPathElement;
        pt = path.getPointAtLength(Number(path.getAttribute("data-p")) * path.getTotalLength());
      }
      const m = marker.getScreenCTM();
      const r = root.getScreenCTM();
      if (m && r) {
        const sp = new DOMPoint(pt.x, pt.y).matrixTransform(m).matrixTransform(r.inverse());
        x = sp.x;
        y = sp.y;
      } else {
        x = pt.x;
        y = pt.y;
      }
    }
    st.to = [x, y];
    const place = () => {
      const k = st.ms > 0 ? (performance.now() - st.start) / st.ms : 1;
      st.at = k >= 1 ? st.to : penAt(st.from, st.to, k);
      if (k >= 1) st.ms = 0;
      tipEl.setAttribute("transform", `translate(${st.at[0]} ${st.at[1]})`);
      st.raf = st.ms > 0 ? requestAnimationFrame(place) : 0;
    };
    if (st.at && !st.ms) {
      const ms = travelMs(dist(st.at, st.to), reducedMotion);
      if (ms > 0) {
        st.from = st.at;
        st.start = performance.now();
        st.ms = ms;
      }
    }
    cancelAnimationFrame(st.raf);
    place();
    tipEl.setAttribute("visibility", "visible");
    // two small taps, once per element shown
    const tapKey = tapped ? (tapped.getAttribute("data-tap") ?? tapped.getAttribute("data-pointed") ?? "") : "";
    if (tapKey !== st.tap) {
      st.tap = tapKey;
      const body = tipEl.firstElementChild;
      body?.classList.remove("pen-tap");
      if (tapKey && !reducedMotion) {
        void (body as SVGGraphicsElement | null)?.getBoundingClientRect();
        body?.classList.add("pen-tap");
      }
    }
  });
  useEffect(() => {
    const st = pen.current;
    return () => {
      cancelAnimationFrame(st.raf);
      window.clearTimeout(st.rest);
    };
  }, []);

  // SN2, the brush: when the lesson goes back (previous beat, a step taken again, the time
  // line), a brush passes over the zone that was written and is not any more. Local animation
  // (ERASER_MS, a short fade with reduced motion); nothing is lost: playing on writes it again.
  const seen = useRef<{ time: number; board: number; boxes: Map<string, Box>; wiped: number }>({ time: 0, board: -1, boxes: new Map(), wiped: 0 });
  const wipedCount = props.wiped ?? 0;
  const [wipe, setWipe] = useState<{ box: Box; key: number } | null>(null);
  useLayoutEffect(() => {
    const boxes = new Map<string, Box>();
    for (const e of state.els) {
      if (!(e.draw > 0) || e.erase > 0 || e.isAsk) continue;
      const box = (layout.els[e.id] as { box?: Box } | undefined)?.box;
      if (box) boxes.set(e.id, movedBox(shifts?.[e.id] ? [box[0] + shifts[e.id][0], box[1] + shifts[e.id][1], box[2], box[3]] : box, figureMoves[e.id]));
    }
    const was = seen.current;
    const back = was.board === state.board && (state.time < was.time - 0.05 || wipedCount > was.wiped);
    const zone = wipedZone(was.boxes, new Set(boxes.keys()), back);
    seen.current = { time: state.time, board: state.board, boxes, wiped: wipedCount };
    if (zone) setWipe((w) => ({ box: zone, key: (w?.key ?? 0) + 1 }));
  }, [state, layout, shifts, figureMoves, wipedCount]);
  useEffect(() => {
    if (!wipe) return;
    const t = window.setTimeout(() => setWipe(null), eraserMs(reducedMotion) + 60);
    return () => window.clearTimeout(t);
  }, [wipe, reducedMotion]);

  // Real boxes of the texts (check.ts): when one is fully written, and at the probe instants
  // of a motion (start, middle, end); not at every frame.
  const { onIssues, onShift } = props;
  const complete = state.els.filter((e) => e.draw >= 1 && e.erase === 0).length;
  const checkKey = `${state.board}|${state.seg}|${complete}|${props.probe ?? ""}|${Object.keys(shifts).length}|${theme}|${font.key}`;
  const lastCheck = useRef("");
  const movesRef = useRef(moves);
  useLayoutEffect(() => {
    movesRef.current = moves;
    const svg = svgRef.current;
    if (!svg || !onIssues || lastCheck.current === checkKey) return;
    lastCheck.current = checkKey;
    const { issues, checked } = checkBoxes(svg, state, layout, scenario, shifts, onShift, movesRef.current, !!props.probe && state.moving);
    onIssues(issues, checked);
  });

  const bg = BOARD_BG[theme];
  // S08j: zoomed out or pulled past an edge, the student sees where the notebook ends
  // the whole notebook without a camera (full-height capture); the camera sets its own view
  const paperH = cahier ? Math.max(900, cahier.height, ...cahier.camera.filter((k) => !onOldPage(k.view)).map((k) => k.view[1] + k.view[3])) + 900 : 900;
  // A2: the board goes on to the right of the notebook where answers are written (their zones)
  const paperW = cahier ? boardWidth((cahier.annexes ?? []).map((a) => a.box)) : 1600;
  const viewBox = cahier && !cam ? `0 0 1600 ${Math.max(900, cahier.height)}` : pagesView(props.zoom ?? 1, active ? layout.els[active.id] : undefined);
  return (
    <svg ref={setSvg} viewBox={viewBox} preserveAspectRatio="xMidYMid meet" className="board" role="img"
      aria-label={cahier ? "Cahier" : "Tableau"} data-layout={cahier ? "cahier" : "pages"}
      style={{ width: "100%", height: "auto", display: "block", background: cam ? OUTSIDE_BG[theme] : bg }}
      onPointerMove={cahier ? (ev) => {
        if (ev.pointerType === "mouse") {
          if (props.onRemoveAnnex) setHoverZone(zoneAt(ev));
          return setHovered(blockAt(ev));
        }
        const pr = press.current;
        if (pr && pressMoved(pr, { x: ev.clientX, y: ev.clientY })) cancelPress(); // a pan
      } : undefined}
      onPointerLeave={cahier ? (ev) => {
        if (ev.pointerType !== "mouse") return;
        setHovered(null);
        setHoverZone(null);
      } : undefined}
      onClick={cahier && onBlockAction ? (ev) => {
        // A1: a click (never the end of a drag: see pan.ts) selects the element under it
        if ((ev.target as globalThis.Element | null)?.closest?.("[data-block-bar], [data-choice], [data-note], [data-note-open]")) return;
        const id = blockAt(ev);
        const b = id ? cahier.blocks.find((x) => x.id === id) : undefined;
        setSelected(b && selectableBlock(b.kind) && b.id !== picked ? { id: b.id, keyboard: false } : null);
      } : undefined}
      onPointerDown={cahier ? (ev) => {
        if (ev.pointerType === "mouse") return;
        cancelPress();
        const at = { clientX: ev.clientX, clientY: ev.clientY };
        press.current = { x: ev.clientX, y: ev.clientY, timer: window.setTimeout(() => {
          press.current = null;
          setHovered(blockAt(at));
        }, LONG_PRESS_MS) };
      } : undefined}
      onPointerCancel={cahier ? cancelPress : undefined}
      onPointerUp={cahier ? (ev) => {
        if (ev.pointerType === "mouse") return;
        if (press.current) {
          cancelPress(); // a short tap: the frame goes (the bar only comes with a long press)
          if (blockAt(ev) !== hovered) setHovered(null);
        }
      } : undefined}>
      <g ref={rootRef}>
        {/* S11h: in full screen the paper goes on at the sides (a wide screen, zoomed out) */}
        <rect x={cam ? -PAPER_SIDE : 0} y={cam ? -PAPER_TOP : 0} width={cam ? paperW + 2 * PAPER_SIDE : 1600} height={paperH + (cam ? PAPER_TOP : 0)} fill={bg} />
        {cam && cahier?.annexes?.filter((a) => !props.hiddenAnnexes?.has(a.step)).map((a) => (
          <AnnexPage key={a.step} annex={a} font={c.font.family} theme={theme} side={PAPER_SIDE}
            onRemove={props.onRemoveAnnex} hover={hoverZone === a.step} />
        ))}
        {dev && !cahier && <DevZones layout={layout} board={state.board} />}
        {cahier && pending && [...pending].filter((f) => drawnIds.has(f)).map((f) => {
          const box = (layout.els[f] as FigureLayout | undefined)?.box;
          return box ? <PendingFigure key={f} id={f} box={movedBox(box, figureMoves[f])} dark={theme === "dark"} /> : null;
        })}
        {markNodes(true)}
        {body.filter((b) => !b.note).map((b) => b.node)}
        {arrows}
        {markNodes(false)}
        {body.filter((b) => b.note).map((b) => b.node)}
        {cahier && props.links && <BlockLinks links={props.links} blocks={cahier.blocks} drawn={drawnIds} at={(b) => (b.kind === "figure" ? shifted(b.id, b.box) : b.box)} />}
        {hoverBlock && <BlockFrame block={hoverBlock} />}
        {menuBlock && <BlockFrame block={menuBlock} onAction={act} selected={!!picked} focusFirst={selected?.keyboard}
          at={menuAt && menuAt.id === menuBlock.id ? [menuAt.x, menuAt.y] : undefined} />}
        {/* A1: each element of the notebook reached with Tab; Enter or Space opens its menu */}
        {cahier && act && cahier.blocks.filter((b) => selectableBlock(b.kind) && drawnIds.has(b.id)).map((b) => {
          const [x, y, w, h] = placed(b).box;
          return (
            <rect key={b.id} data-block-key={b.id} className="block-key" tabIndex={0} role="button" aria-haspopup="menu"
              aria-expanded={picked === b.id} aria-label={blockLabel(b.kind)} x={x - 8} y={y - 8} width={w + 16} height={h + 16}
              rx={10} fill="none" pointerEvents="none"
              onFocus={() => setHovered(b.id)} onBlur={() => setHovered((h) => (h === b.id ? null : h))}
              onKeyDown={(e) => {
                if (e.key !== "Enter" && e.key !== " ") return;
                e.preventDefault();
                e.stopPropagation();
                setSelected({ id: b.id, keyboard: true });
              }} />
          );
        })}
        {cahier && props.pointed?.map((id) => {
          const b = cahier.blocks.find((x) => x.id === id);
          if (!b) return null;
          const [x, y, w, h] = b.kind === "figure" ? shifted(b.id, b.box) : b.box;
          return (
            <rect key={id} data-pointed={id} className="pointed" x={x - 12} y={y - 10} width={w + 24} height={h + 20} rx={14}
              fill="#FFE066" fillOpacity={0.18} stroke={BRAND} strokeWidth={2.5} strokeOpacity={0.85} pointerEvents="none" />
          );
        })}
        {wipe && <Eraser key={wipe.key} box={wipe.box} ms={eraserMs(reducedMotion)} reduced={reducedMotion} dark={theme === "dark"} />}
        <g ref={tipRef} data-pen visibility="hidden" pointerEvents="none">
          <g>
            <g transform="rotate(-35)">
              <rect x={-5} y={-46} width={10} height={36} rx={3} fill={BRAND} opacity={0.9} />
              <path d="M-5 -10 L0 0 L5 -10 Z" fill={BRAND} />
            </g>
            <circle r={3.5} fill={BRAND} />
          </g>
        </g>
        {props.subtitle && <text x={800} y={SUBTITLE_Y + 46} textAnchor="middle" fontFamily='"Griboard Lexend", system-ui' fontSize={28}
          fill={theme === "dark" ? "#B9C3C6" : "#4C5A5D"} data-say>
          {state.say}
        </text>}
      </g>
    </svg>
  );
}

/** S13m: an annex page: fresh paper over the notebook's background, its title written with the
 * felt pen at its top (« Ta question », « Autrement »…), underlined. */
function AnnexPage({ annex, font, theme, side, onRemove, hover = false }: { annex: Annex; font: string; theme: Theme; side: number; onRemove?: (steps: string[]) => void; hover?: boolean }) {
  const [x, y, w, h] = annex.box;
  if (!onOldPage(annex.box)) {
    // A2: an answer zone on the board itself, right of the notebook: a light frame, its title
    // R27: a small cross at its top right corner (on hover, and reached with Tab) takes it away
    const remove = () => onRemove?.(annex.steps?.length ? annex.steps : [annex.step]);
    return (
      <g data-annex={annex.step} data-zone="1" pointerEvents="none">
        {onRemove && (
          <g className={`annex-x${hover ? " on" : ""}`} data-annex-x={annex.step} role="button" tabIndex={0} pointerEvents="all"
            aria-label={`Retirer « ${annex.title} » du tableau`} transform={`translate(${x + w - 64} ${y + 52})`}
            onClick={(ev) => {
              ev.stopPropagation();
              remove();
            }}
            onPointerDown={(ev) => ev.stopPropagation()}
            onKeyDown={(ev) => {
              if (ev.key !== "Enter" && ev.key !== " ") return;
              ev.preventDefault();
              ev.stopPropagation();
              remove();
            }}>
            <title>Retirer du tableau</title>
            <circle r={24} fill={BOARD_BG[theme]} stroke={BRAND} strokeOpacity={0.35} strokeWidth={2.5} />
            <path d="M-8 -9 L9 8 M8 -8 L-9 9" stroke={BRAND} strokeWidth={3.5} strokeLinecap="round" fill="none" />
          </g>
        )}
        <rect x={x - 8} y={y + 8} width={w} height={h - 16} rx={18} fill="none" stroke={BRAND} strokeOpacity={0.22} strokeWidth={3} strokeDasharray="14 12" />
        <g className="annex-title">
          <text x={x + 36} y={y + 72} fontFamily={`"${font}"`} fontSize={52} fill={BRAND} data-annex-title={annex.title}>
            {annex.title}
          </text>
          <path d={`M${x + 34} ${y + 90} q 180 -8 ${Math.max(200, annex.title.length * 26)} -2`} stroke={BRAND} strokeWidth={4} strokeLinecap="round" fill="none" opacity={0.6} />
        </g>
      </g>
    );
  }
  return (
    <g data-annex={annex.step} pointerEvents="none">
      <rect x={-side} y={y - 900} width={1600 + 2 * side} height={h + 1800} fill={OUTSIDE_BG[theme]} />
      <rect x={6} y={y + 8} width={1600 - 6} height={h} rx={8} fill="#000" opacity={0.08} />
      <rect x={0} y={y} width={1600} height={h} rx={8} fill={BOARD_BG[theme]} />
      <g className="annex-title">
        <text x={60} y={y + 72} fontFamily={`"${font}"`} fontSize={52} fill={BRAND} data-annex-title={annex.title}>
          {annex.title}
        </text>
        <path d={`M58 ${y + 90} q 180 -8 ${Math.max(200, annex.title.length * 26)} -2`} stroke={BRAND} strokeWidth={4} strokeLinecap="round" fill="none" opacity={0.6} />
      </g>
    </g>
  );
}

function DevZones({ layout, board }: { layout: NonNullable<Prepared["layout"]>; board: number }) {
  const zones = layout.boards[board]?.zones ?? {};
  return (
    <g opacity={0.5} pointerEvents="none">
      <rect x={0} y={SUBTITLE_Y} width={1600} height={72} fill="#0E8C96" opacity={0.06} />
      <rect x={1376} y={0} width={224} height={112} fill="#0E8C96" opacity={0.06} />
      {board > 0 && <rect x={0} y={0} width={320} height={180} fill="#0E8C96" opacity={0.06} />}
      {Object.entries(zones).map(([id, [x, y, w, h]]) => (
        <rect key={id} x={x} y={y} width={w} height={h} fill="none" stroke="#0E8C96" strokeOpacity={0.25} strokeDasharray="2 6" />
      ))}
    </g>
  );
}

/** Drawings shown whole, without a scenario (symbol catalogue). */
export function StaticDrawing({ els, theme, rough = 1, dark = {}, font }: { els: Element[]; theme: Theme; rough?: number; dark?: Prepared["dark"]; font: BoardFont }) {
  const byId = indexElementsOf(els);
  const c: Ctx = { theme, font, env: {}, lang: "fr", dark, byId, metrics: {} as Prepared["metrics"], rough };
  return (
    <>
      {els.map((el) => (
        <Parts key={el.id} parts={shapeParts(el, {}, () => undefined)} p={1} fade={false} c={c} tip={false} />
      ))}
    </>
  );
}

function indexElementsOf(els: Element[]): Map<string, Element> {
  const out = new Map<string, Element>();
  const add = (el: Element) => {
    out.set(el.id, el);
    if (el.type === "group") el.items.forEach((x) => add(x as Element));
  };
  els.forEach(add);
  return out;
}
