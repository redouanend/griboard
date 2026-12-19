// BETA1: the remarks of the beta, noted during the lesson without hiding the board (the
// « Remarque » button, components/remarques/RemarkButton.tsx). The lesson goes on while the
// student writes. Each remark joins its context (lesson, step, beat, moment, tutor, mode,
// browser, screen size; never a capture) and goes to the API (POST /remarques, 60 per hour).
// Shown when the API says so (GET /beta, setting BETA_REMARQUES): removed without a rebuild.
import { apiPath } from "@/lib/api";
import { writeInit } from "@/lib/compte/account";

export const REMARK_MAX = 2000;
export const NOTED_MS = 1500; // « ✓ Noté » near the button
export const NOTED = "✓ Noté";
const UNREACHABLE = "La remarque n'est pas partie : réessaie dans un instant.";
const NEED_ACCOUNT = "Connecte-toi pour envoyer une remarque.";

export interface RemarkContext {
  lesson: string; // the session id
  board: string; // the title of the board
  step: string; // the step id
  beat: number | null; // index of the beat in the step
  part: string; // "beat", "ask", "solution", "transition"
  moment: number; // s into the lesson (its timeline at 1x)
}

export interface RemarkWhere extends RemarkContext {
  tutor: string;
  mode: string;
}

/** The bubble: open or not, and the draft (kept by a click elsewhere). */
export interface Bubble {
  open: boolean;
  draft: string;
}

export const CLOSED: Bubble = { open: false, draft: "" };

export type BubbleEvent =
  | { kind: "open" }
  | { kind: "type"; text: string }
  | { kind: "outside" } // a click elsewhere: closed, the draft kept
  | { kind: "escape" } // closed without sending (the draft dropped)
  | { kind: "sent" }; // sent: closed, emptied

export function bubbleStep(b: Bubble, e: BubbleEvent): Bubble {
  switch (e.kind) {
    case "open":
      return { ...b, open: true };
    case "type":
      return { ...b, draft: e.text.slice(0, REMARK_MAX) };
    case "outside":
      return { ...b, open: false };
    case "escape":
    case "sent":
      return CLOSED;
  }
}

export interface KeyLike {
  key: string;
  shiftKey?: boolean;
  ctrlKey?: boolean;
  metaKey?: boolean;
  altKey?: boolean;
  isComposing?: boolean;
  target?: unknown;
}

/** A key typed in the bubble: Enter sends (Shift+Enter: a new line), Escape closes. */
export function bubbleKey(e: KeyLike): "send" | "close" | null {
  if (e.isComposing) return null;
  if (e.key === "Escape") return "close";
  if (e.key === "Enter" && !e.shiftKey && !e.ctrlKey && !e.metaKey && !e.altKey) return "send";
  return null;
}

function typing(target: unknown): boolean {
  const t = target as { tagName?: string; isContentEditable?: boolean } | null;
  if (!t || typeof t.tagName !== "string") return false;
  const tag = t.tagName.toUpperCase();
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || !!t.isContentEditable;
}

/** `R` opens the bubble, only when no field has the focus and no modifier is held. */
export function opensBubble(e: KeyLike): boolean {
  return (e.key === "r" || e.key === "R") && !e.ctrlKey && !e.metaKey && !e.altKey && !typing(e.target);
}

/** « Chrome 131 », « Firefox 133 », « Safari 18 », « Edge 131 » (the user agent, short). */
export function browserName(ua: string): string {
  const find = (rx: RegExp) => rx.exec(ua)?.[1];
  const edge = find(/Edg(?:e|A|iOS)?\/(\d+)/);
  if (edge) return `Edge ${edge}`;
  const opera = find(/OPR\/(\d+)/);
  if (opera) return `Opera ${opera}`;
  const firefox = find(/(?:Firefox|FxiOS)\/(\d+)/);
  if (firefox) return `Firefox ${firefox}`;
  const chrome = find(/(?:Chrome|CriOS)\/(\d+)/);
  if (chrome) return `Chrome ${chrome}`;
  const safari = /Safari\//.test(ua) ? find(/Version\/(\d+)/) : undefined;
  if (safari) return `Safari ${safari}`;
  return ua.slice(0, 60) || "inconnu";
}

export function remarkBody(text: string, w: RemarkWhere, browser: string, screen: string) {
  return {
    texte: text.trim().slice(0, REMARK_MAX),
    lecon: w.lesson.slice(0, 64),
    tableau: w.board.slice(0, 120),
    etape: w.step.slice(0, 40),
    temps: w.beat !== null && w.beat >= 0 ? Math.round(w.beat) : null,
    partie: w.part.slice(0, 16),
    moment: Number.isFinite(w.moment) && w.moment >= 0 ? Math.round(w.moment * 10) / 10 : null,
    tuteur: w.tutor.slice(0, 40),
    mode: w.mode.slice(0, 40),
    navigateur: browser.slice(0, 300),
    ecran: screen.slice(0, 20),
  };
}

export interface RemarkAnswer {
  ok: boolean;
  message: string;
  code?: string; // "compte": nobody signed in; "trop": the limit per hour; "ferme": beta over
}

export async function sendRemark(text: string, w: RemarkWhere, fetcher: typeof fetch = fetch): Promise<RemarkAnswer> {
  const browser = typeof navigator === "undefined" ? "" : browserName(navigator.userAgent);
  const screen = typeof window === "undefined" ? "" : `${window.innerWidth}x${window.innerHeight}`;
  try {
    const res = await fetcher(apiPath("remarques"), writeInit("POST", remarkBody(text, w, browser, screen)));
    if (res.ok) return { ok: true, message: NOTED };
    if (res.status === 401) return { ok: false, message: NEED_ACCOUNT, code: "compte" };
    const body = (await res.json().catch(() => ({}))) as { detail?: unknown; code?: unknown };
    return {
      ok: false,
      message: typeof body.detail === "string" ? body.detail : UNREACHABLE,
      ...(typeof body.code === "string" ? { code: body.code } : {}),
    };
  } catch {
    return { ok: false, message: UNREACHABLE };
  }
}

/** GET /beta: is the « Remarque » button shown? (false when the API cannot be reached) */
export async function readBeta(fetcher: typeof fetch = fetch): Promise<boolean> {
  try {
    const res = await fetcher(apiPath("beta"), { cache: "no-store" });
    if (!res.ok) return false;
    return ((await res.json()) as { remarques?: unknown }).remarques === true;
  } catch {
    return false;
  }
}

// --- where the button and the bubble go -------------------------------------------------------

export interface Box {
  left: number;
  top: number;
  width: number;
  height: number;
}

export const GAP = 8; // between the button, its neighbours and the bubble
export const EDGE = 12; // from the edges of the screen
const STEP = 16; // the bubble climbs by this much while it covers something
const SLIDE = 48; // … and slides left by this much

export function overlaps(a: Box, b: Box): boolean {
  return a.left < b.left + b.width && b.left < a.left + a.width && a.top < b.top + b.height && b.top < a.top + a.height;
}

/** The button: in the bottom band of the controls (never drawn on: the board keeps it free),
 * just left of the playback pill (`anchor`), vertically centred on it; without it, the
 * bottom-right corner. Returns its top-left corner. */
export function placeButton(anchor: Box | null, button: { width: number; height: number }, view: { width: number; height: number }, bar: Box | null = null, avoid: Box | null = null) {
  // FIA1: no pill (the full bar of the controls, on a computer): above the bar, at its right,
  // never over its last buttons (« Réglages » was hidden under it), left of `avoid` (the big
  // arrow « Suivant ») when it is there
  if (!anchor && bar && bar.height > 0) {
    const at = { left: view.width - EDGE - button.width, top: Math.round(bar.top - GAP - button.height) };
    if (avoid && avoid.width > 0 && overlaps({ ...at, ...button }, avoid)) at.left = Math.max(EDGE, Math.round(avoid.left - GAP - button.width));
    return at;
  }
  if (!anchor) return { left: view.width - EDGE - button.width, top: view.height - EDGE - button.height };
  return {
    left: Math.max(EDGE, anchor.left - GAP - button.width),
    top: Math.round(anchor.top + (anchor.height - button.height) / 2),
  };
}

/** The bubble beside the button: above it (right-aligned with it, then with the screen's right
 * edge, then left-aligned with it, then further left), climbing until it covers none of the `obstacles` (what is
 * written on the board, the subtitle, the controls, Gribou). None free: above the button. */
export function placeBubble(button: Box, size: { width: number; height: number }, view: { width: number; height: number }, obstacles: Box[]): { left: number; top: number } {
  const w = Math.min(size.width, view.width - 2 * EDGE);
  const clampX = (x: number) => Math.min(Math.max(EDGE, x), view.width - EDGE - w);
  const xs = [clampX(button.left + button.width - w), clampX(view.width - EDGE - w), clampX(button.left)];
  for (let x = xs[0] - SLIDE; x > EDGE - SLIDE; x -= SLIDE) xs.push(clampX(x)); // then further left
  const start = button.top - GAP - size.height;
  for (let top = start; top >= EDGE; top -= STEP)
    for (const left of xs) {
      const box = { left, top, width: w, height: size.height };
      if (!obstacles.some((o) => overlaps(box, o))) return { left, top };
    }
  return { left: xs[0], top: Math.max(EDGE, start) };
}
