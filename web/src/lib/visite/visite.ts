// SG2: the guided tour by Gribou. At the end of the student's FIRST board, Gribou says bravo and
// offers to show the features (« Vas-y » / « Pas la peine, t'inquiète »), once per student (kept
// in the browser; the same object goes to the account with block J). The tour can be started
// again from the menu « ⋯ » (« Visite guidée »). Gribou walks to each element (found by its
// attribute `data-visite`, never by its text), points at it, says one short phrase (bubble and
// cached voice), then goes on. An element that is not there (narrow screen, no block drawn) is
// skipped; a closed menu is opened while it is shown, then closed again.
// The texts are in one file only (api/config/tuteurs.toml, `[gribou.visite]`), read from the API.

export type VisitePage = "lecon" | "accueil";
export type Opens = "menu" | "bloc";
export interface VisiteStep {
  id: string; // the value of `data-visite` and the key of its phrase (`visite.<id>`)
  page: VisitePage;
  opens?: Opens; // what must be opened while it is shown
}

export const STEPS: readonly VisiteStep[] = [
  { id: "question", page: "lecon" },
  { id: "main", page: "lecon" },
  { id: "detail", page: "lecon", opens: "bloc" },
  { id: "focus", page: "lecon" },
  { id: "menu", page: "lecon", opens: "menu" },
  { id: "modes", page: "accueil" },
  { id: "fichier", page: "accueil" },
  { id: "lien", page: "accueil" },
  { id: "tableaux", page: "accueil" },
  { id: "major", page: "accueil" },
];
export const PROPOSAL = "proposition";
export const LAST = "fin"; // said at the end of the tour, Gribou where it is

export function stepsOf(page: VisitePage): VisiteStep[] {
  return STEPS.filter((s) => s.page === page);
}

/** The index of the next step from `from` whose element is there (`present`), else -1: the
 * absent ones are skipped. */
export function nextPresent(steps: readonly VisiteStep[], from: number, present: (s: VisiteStep) => boolean): number {
  for (let i = Math.max(0, from); i < steps.length; i++) if (present(steps[i])) return i;
  return -1;
}

// --- where the bubble goes ------------------------------------------------------------------

export interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}
const GAP = 10;
const MARGIN = 8;
const hits = (a: Box, b: Box) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;

/** Gribou's bubble (`w` × `h`) next to Gribou (`by`): above, below, then on the side away from
 * the element shown (`target`), inside `area`, never over the element nor over Gribou when it
 * can; else the place that covers the least of the element. */
export function bubbleSpot(by: Box, target: Box, area: Box, w: number, h: number): { x: number; y: number } {
  const clampX = (x: number) => Math.max(area.x + MARGIN, Math.min(area.x + area.w - w - MARGIN, x));
  const clampY = (y: number) => Math.max(area.y + MARGIN, Math.min(area.y + area.h - h - MARGIN, y));
  const mid = by.x + by.w / 2 - w / 2;
  const away = by.x + by.w / 2 < target.x + target.w / 2 ? -1 : 1; // the target is on Gribou's right: go left
  const tries = [
    { x: clampX(mid), y: by.y - GAP - h },
    { x: clampX(mid), y: by.y + by.h + GAP },
    { x: away < 0 ? by.x - GAP - w : by.x + by.w + GAP, y: clampY(by.y + by.h / 2 - h / 2) },
    { x: away < 0 ? by.x + by.w + GAP : by.x - GAP - w, y: clampY(by.y + by.h / 2 - h / 2) },
  ];
  const inside = (b: Box) => b.x >= area.x + MARGIN - 0.5 && b.y >= area.y + MARGIN - 0.5 && b.x + b.w <= area.x + area.w - MARGIN + 0.5 && b.y + b.h <= area.y + area.h - MARGIN + 0.5;
  const box = (t: { x: number; y: number }) => ({ ...t, w, h });
  const good = tries.find((t) => inside(box(t)) && !hits(box(t), target) && !hits(box(t), by));
  if (good) return good;
  const cover = (t: { x: number; y: number }) => {
    const b = { x: clampX(t.x), y: clampY(t.y), w, h };
    const ox = Math.max(0, Math.min(b.x + w, target.x + target.w) - Math.max(b.x, target.x));
    const oy = Math.max(0, Math.min(b.y + h, target.y + target.h) - Math.max(b.y, target.y));
    return ox * oy;
  };
  const best = [...tries].sort((a, b) => cover(a) - cover(b))[0];
  return { x: clampX(best.x), y: clampY(best.y) };
}

// --- kept for the student ------------------------------------------------------------------

type Store = Pick<Storage, "getItem" | "setItem">;
/** One key, one small object: block J syncs this object with the account (field `visite`). */
export const VISITE_KEY = "griboard.visite";
export interface VisiteKept {
  proposee: boolean; // the offer was shown (whatever the answer): never again
  faite: boolean; // the tour was seen to its end at least once
}
const NONE: VisiteKept = { proposee: false, faite: false };

export function readVisite(store: Store | null | undefined): VisiteKept {
  try {
    const raw = JSON.parse(store?.getItem(VISITE_KEY) ?? "null") as Partial<VisiteKept> | null;
    if (!raw || typeof raw !== "object") return { ...NONE };
    return { proposee: raw.proposee === true, faite: raw.faite === true };
  } catch {
    return { ...NONE };
  }
}

export function keepVisite(store: Store | null | undefined, patch: Partial<VisiteKept>): void {
  try {
    store?.setItem(VISITE_KEY, JSON.stringify({ ...readVisite(store), ...patch }));
  } catch {
    /* storage full or refused: the offer may come back, nothing worse */
  }
}

/** The offer on the end card: only the first time, and only with the texts of the tour. */
export function mayPropose(store: Store | null | undefined, texts: VisiteTexts | null): boolean {
  return !!texts?.[PROPOSAL] && !readVisite(store).proposee;
}

/** The tour goes on on the home page after a page change (session only). */
export const SUITE_KEY = "griboard.visite.suite";

// --- the texts (GET /api/voix/gribou/visite) --------------------------------------------------

export type VisiteTexts = Record<string, string>;

export function readTexts(raw: unknown): VisiteTexts | null {
  const steps = (raw as { etapes?: unknown } | null)?.etapes;
  if (!steps || typeof steps !== "object") return null;
  const out: VisiteTexts = {};
  for (const [k, v] of Object.entries(steps)) if (typeof v === "string" && v.trim()) out[k] = v.trim();
  return Object.keys(out).length ? out : null;
}

let loading: Promise<VisiteTexts | null> | null = null;
export function loadTexts(): Promise<VisiteTexts | null> {
  loading ??= fetch("/api/voix/gribou/visite")
    .then((r) => (r.ok ? r.json() : null))
    .then(readTexts)
    .catch(() => null)
    .then((t) => {
      if (!t) loading = null; // tried again next time
      return t;
    });
  return loading;
}

export function phraseUrl(id: string): string {
  return `/api/voix/gribou/dire/${encodeURIComponent(`visite.${id}`)}`;
}

/** How long a phrase stays when it is not heard (no voice): time to read it. */
export function readMs(text: string): number {
  return 1400 + 320 * text.split(/\s+/).filter(Boolean).length;
}
export const AFTER_MS = 900; // after the phrase, before the next step

// --- the events between the pieces (end card, menu « ⋯ », board, the tour) ---------------------

export const START = "griboard:visite";
export const OPEN = "griboard:visite-ouvre";
export const RUNNING = "griboard:visite-en-cours";

type Target = Pick<EventTarget, "dispatchEvent" | "addEventListener" | "removeEventListener">;
const win = (): Target | null => (typeof window === "undefined" ? null : window);

/** Starts the tour (end card « Vas-y », menu « ⋯ »). */
export function startVisite(on: Target | null = win()): void {
  on?.dispatchEvent(new CustomEvent(START));
}
/** Opens (or closes) what a step shows: the menu « ⋯ », the bar of a block. */
export function openFor(what: Opens, open: boolean, on: Target | null = win()): void {
  on?.dispatchEvent(new CustomEvent(OPEN, { detail: { what, open } }));
}
/** The tour runs or stops (the lesson pauses while it runs). */
export function tellRunning(running: boolean, on: Target | null = win()): void {
  on?.dispatchEvent(new CustomEvent(RUNNING, { detail: { running } }));
}

export function onStart(fn: () => void, on: Target | null = win()): () => void {
  const h = () => fn();
  on?.addEventListener(START, h);
  return () => on?.removeEventListener(START, h);
}
export function onOpen(fn: (what: Opens, open: boolean) => void, on: Target | null = win()): () => void {
  const h = (e: Event) => {
    const d = (e as CustomEvent<{ what: Opens; open: boolean }>).detail;
    if (d) fn(d.what, d.open);
  };
  on?.addEventListener(OPEN, h);
  return () => on?.removeEventListener(OPEN, h);
}
export function onRunning(fn: (running: boolean) => void, on: Target | null = win()): () => void {
  const h = (e: Event) => fn(!!(e as CustomEvent<{ running: boolean }>).detail?.running);
  on?.addEventListener(RUNNING, h);
  return () => on?.removeEventListener(RUNNING, h);
}
