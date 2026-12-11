// C2 (DECISIONS 10/12 14 h 30): the board actions of the register (`api/app/generation/actions.py`),
// carried out by the code at the end of the sentence said, each request one transaction of an
// undo / redo history (before / after). A going back to a step keeps what the student erased on
// purpose before that step. Pure, tested by Vitest.

import type { BoardState } from "@/lib/board/state";
import { wipedBoard } from "./wiped";

export type ActName = "effacer_tout" | "effacer" | "annuler" | "retablir" | "ecriture" | "surligner" | "couleur";
export interface BoardAct {
  nom: ActName;
  cible?: string;
  valeur?: string;
}

/** What the student's actions changed on the board (the lesson's own drawing apart). */
export interface Edits {
  wiped: string[]; // elements erased
  size: number; // writing size for the rest of the lesson (1: as written)
  marks: string[]; // elements highlighted
  colors: Record<string, string>; // element → colour name
}
export const NO_EDITS: Edits = { wiped: [], size: 1, marks: [], colors: {} };

/** C3: a move in the lesson, undone by « annule » (where we were): back from the step `from`
 * to the step `to`, or a jump forward from `from` (the plan after it was `before`). */
export type Nav = { kind: "back"; from: string; to: string } | { kind: "ahead"; from: string; before: string[] };
/** C3: a move to carry out (undo: where we were; redo: the move again). */
export interface Move {
  nav: Nav;
  dir: "undo" | "redo";
}

/** Each transaction: the edits before it (undo goes back to them) and after it (redo). C3: or
 * a move in the lesson (`nav`), the edits unchanged. */
export interface Tx {
  before: Edits;
  after: Edits;
  nav?: Nav;
  ui?: UiChange; // R19: a setting changed by a direct order (speed, subtitles, full screen)
}
/** R19: a setting of the lesson changed by a direct order, undone by « remets ». */
export type UiName = "vitesse" | "sous_titres" | "plein_ecran";
export interface UiChange {
  name: UiName;
  before: number | boolean;
  after: number | boolean;
}
/** R19: a setting to put back (undo) or again (redo). */
export interface UiSet {
  name: UiName;
  value: number | boolean;
}
export interface History {
  past: Tx[];
  future: Tx[];
}
export const NO_HISTORY: History = { past: [], future: [] };
const HISTORY_MAX = 30;

export const SIZES = [0.8, 1, 1.25, 1.5, 1.75] as const;
export const COLORS: Record<string, string> = {
  rouge: "#D64545",
  bleu: "#2F6FD6",
  vert: "#2E9E5B",
  orange: "#E8892B",
  violet: "#8A4FD1",
};
const NAMES: readonly ActName[] = ["effacer_tout", "effacer", "annuler", "retablir", "ecriture", "surligner", "couleur"];

/** The actions of an answer of the API (anything unreadable left out). */
export function readActs(raw: unknown): BoardAct[] {
  if (!Array.isArray(raw)) return [];
  const out: BoardAct[] = [];
  for (const a of raw.slice(0, 6)) {
    if (!a || typeof a !== "object") continue;
    const r = a as Record<string, unknown>;
    if (typeof r.nom !== "string" || !NAMES.includes(r.nom as ActName)) continue;
    const act: BoardAct = { nom: r.nom as ActName };
    if (typeof r.cible === "string" && r.cible) act.cible = r.cible.slice(0, 60);
    if (typeof r.valeur === "string" && r.valeur) act.valeur = r.valeur.slice(0, 20);
    out.push(act);
  }
  return out;
}

interface El {
  id: string;
  draw: number;
  erase: number;
  isAsk?: boolean;
}

/** « efface le tableau »: every element shown but the programme and the « À toi » boxes. */
export function shownIds(els: readonly El[], wiped: readonly string[]): string[] {
  return els.filter((e) => e.draw > 0 && e.erase < 1 && !e.isAsk && !e.id.startsWith("g_prog") && !wiped.includes(e.id)).map((e) => e.id);
}

export interface Done {
  edits: Edits;
  history: History;
  moves: Move[]; // C3: moves in the lesson undone or redone (carried out by the screen)
  ui: UiSet[]; // R19: settings undone or redone (carried out by the screen)
  notes: string[]; // what was done, shown after it is (never announced before)
  failed: string; // one sentence for an action that could not be done ("" when none)
}

const sameEdits = (a: Edits, b: Edits) => JSON.stringify(a) === JSON.stringify(b);

/** Carries out the actions in order: the changes of the board make one transaction (undone at
 * once by « annule »); « annule » / « rétablis » walk the history (several levels). */
export function run(edits: Edits, history: History, acts: readonly BoardAct[], els: readonly El[]): Done {
  let cur = edits;
  let hist = history;
  let open: Edits | null = null; // the edits before the transaction being made
  const notes: string[] = [];
  const moves: Move[] = [];
  const ui: UiSet[] = [];
  let failed = "";
  const close = () => {
    if (open && !sameEdits(open, cur)) hist = { past: [...hist.past, { before: open, after: cur }].slice(-HISTORY_MAX), future: [] };
    open = null;
  };
  const fail = (why: string) => {
    failed = failed || why;
  };
  for (const a of acts) {
    if (a.nom === "annuler" || a.nom === "retablir") {
      close();
      const from = a.nom === "annuler" ? hist.past : hist.future;
      const tx = from[from.length - 1];
      if (!tx) {
        fail(a.nom === "annuler" ? "Il n'y a rien à annuler." : "Il n'y a rien à rétablir.");
        continue;
      }
      if (tx.ui) {
        // R19: a setting changed by a direct order: back as it was (or changed again)
        ui.push({ name: tx.ui.name, value: a.nom === "annuler" ? tx.ui.before : tx.ui.after });
        hist = a.nom === "annuler"
          ? { past: hist.past.slice(0, -1), future: [...hist.future, tx] }
          : { past: [...hist.past, tx], future: hist.future.slice(0, -1) };
        notes.push(a.nom === "annuler" ? "Annulé" : "Rétabli");
        continue;
      }
      if (tx.nav) {
        // C3: a move in the lesson: back where we were (or the move again); a jump forward
        // undone cannot be redone (its plan was given back to the API)
        moves.push({ nav: tx.nav, dir: a.nom === "annuler" ? "undo" : "redo" });
        const redo = tx.nav.kind === "back" ? [tx] : [];
        hist = a.nom === "annuler"
          ? { past: hist.past.slice(0, -1), future: [...hist.future, ...redo] }
          : { past: [...hist.past, tx], future: hist.future.slice(0, -1) };
        notes.push(a.nom === "annuler" ? "Annulé" : "Rétabli");
        continue;
      }
      if (a.nom === "annuler") {
        cur = tx.before;
        hist = { past: hist.past.slice(0, -1), future: [...hist.future, tx] };
        notes.push("Annulé");
      } else {
        cur = tx.after;
        hist = { past: [...hist.past, tx], future: hist.future.slice(0, -1) };
        notes.push("Rétabli");
      }
      continue;
    }
    open = open ?? cur;
    const visible = new Set(shownIds(els, cur.wiped));
    if (a.nom === "effacer_tout") {
      const gone = [...visible];
      if (!gone.length) {
        fail("Le tableau est déjà vide.");
        continue;
      }
      cur = { ...cur, wiped: [...cur.wiped, ...gone] };
      notes.push("Tableau effacé");
    } else if (a.nom === "effacer") {
      if (!a.cible || !visible.has(a.cible)) {
        fail("Je ne trouve pas cet élément au tableau.");
        continue;
      }
      cur = { ...cur, wiped: [...cur.wiped, a.cible] };
      notes.push("Effacé");
    } else if (a.nom === "ecriture") {
      const i = SIZES.indexOf(cur.size as (typeof SIZES)[number]);
      const next = SIZES[Math.max(0, Math.min(SIZES.length - 1, (i < 0 ? 1 : i) + (a.valeur === "moins" ? -1 : 1)))];
      if (next === cur.size) {
        fail(a.valeur === "moins" ? "C'est déjà la plus petite écriture." : "C'est déjà la plus grande écriture.");
        continue;
      }
      cur = { ...cur, size: next };
      notes.push(a.valeur === "moins" ? "Écriture plus petite" : "Écriture plus grande");
    } else if (a.nom === "surligner" || a.nom === "couleur") {
      if (!a.cible || !visible.has(a.cible)) {
        fail("Je ne trouve pas cet élément au tableau.");
        continue;
      }
      if (a.nom === "surligner") {
        cur = { ...cur, marks: [...new Set([...cur.marks, a.cible])] };
        notes.push("Surligné");
      } else {
        const colors = { ...cur.colors };
        if (a.valeur && COLORS[a.valeur]) colors[a.cible] = a.valeur;
        else delete colors[a.cible]; // « noir »: its own ink again
        cur = { ...cur, colors };
        notes.push(a.valeur && COLORS[a.valeur] ? `En ${a.valeur}` : "Couleur d'origine");
      }
    }
  }
  close();
  return { edits: cur, history: hist, moves, ui, notes, failed };
}

/** C3: a move in the lesson joins the history (« annule » brings back where we were); what
 * could be redone is forgotten, as for any new change. */
export function withNav(history: History, edits: Edits, nav: Nav): History {
  return { past: [...history.past, { before: edits, after: edits, nav }].slice(-HISTORY_MAX), future: [] };
}

/** R19: a setting changed by a direct order joins the history (« remets » puts it back). */
export function withUi(history: History, edits: Edits, ui: UiChange): History {
  if (ui.before === ui.after) return history;
  return { past: [...history.past, { before: edits, after: edits, ui }].slice(-HISTORY_MAX), future: [] };
}

/** C2 (corrects R10 (d)): back to a step, what the student erased before that step stays erased;
 * what the step and the steps after it draw again shows (they are played again). */
export function keptOnBack(edits: Edits, els: readonly { id: string; seg: number }[], firstSeg: number): Edits {
  const before = new Set(els.filter((e) => e.seg < firstSeg).map((e) => e.id));
  const keep = (id: string) => before.has(id);
  const colors = Object.fromEntries(Object.entries(edits.colors).filter(([id]) => keep(id)));
  return { ...edits, wiped: edits.wiped.filter(keep), marks: edits.marks.filter(keep), colors };
}

/** The board as the student's actions left it: elements erased, highlighted. */
export function editedBoard(state: BoardState, edits: Edits): BoardState {
  const wiped = wipedBoard(state, edits.wiped);
  if (!edits.marks.length) return wiped;
  const marked = new Set(edits.marks);
  return { ...wiped, els: wiped.els.map((e) => (marked.has(e.id) && !e.hl ? { ...e, hl: { color: null, p: 1 } } : e)) };
}

/** The colours set by the student, as inks of the board (element → colour). */
export function inksOf(edits: Edits): Record<string, string> {
  return Object.fromEntries(Object.entries(edits.colors).flatMap(([id, c]) => (COLORS[c] ? [[id, COLORS[c]]] : [])));
}

type Box = [number, number, number, number];
/** The view of the notebook with the writing `size` times bigger: narrower, same top, kept
 * centred on the view of the lesson (the camera still follows it). */
export function sizedView(v: Box, size: number, width: number): Box {
  if (size === 1) return v;
  const w = v[2] / size;
  const h = v[3] / size;
  const cx = v[0] + v[2] / 2;
  const x = Math.max(0, Math.min(Math.max(0, width - w), cx - w / 2));
  return [x, Math.max(0, v[1]), w, h];
}
