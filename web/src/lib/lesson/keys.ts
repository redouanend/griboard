// Keyboard shortcuts of the lesson screen: space (play / pause, or "Suivant" in step mode),
// left and right arrows (previous / next beat), F (full screen), S (subtitles).
// Notebook (cahier, S08j): up / down arrows, Page up / Page down and Shift + left / right move
// it; + and - zoom (panKey).

export type KeyAction = "toggle" | "prev" | "next" | "fullscreen" | "subtitles" | "hand";

export interface KeyLike {
  key: string;
  ctrlKey?: boolean;
  metaKey?: boolean;
  altKey?: boolean;
  shiftKey?: boolean;
  target?: unknown; // the focused element: no shortcut while typing
}

function isTyping(target: unknown): boolean {
  const t = target as { tagName?: string; isContentEditable?: boolean } | null;
  if (!t || typeof t.tagName !== "string") return false;
  const tag = t.tagName.toUpperCase();
  return tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT" || !!t.isContentEditable;
}

export function keyAction(e: KeyLike): KeyAction | null {
  if (e.ctrlKey || e.metaKey || e.altKey || isTyping(e.target)) return null;
  switch (e.key) {
    case " ":
    case "Spacebar":
      return "toggle";
    case "ArrowLeft":
      return "prev";
    case "ArrowRight":
      return "next";
    case "f":
    case "F":
      return "fullscreen";
    case "s":
    case "S":
      return "subtitles";
    case "h":
    case "H":
      return "hand"; // S12: the raised hand
    default:
      return null;
  }
}

/** A key that moves the notebook (cahier): a move in fractions of the view, or a zoom factor. */
export interface PanKey {
  dx: number;
  dy: number;
  zoom?: number;
}

export function panKey(e: KeyLike): PanKey | null {
  if (e.ctrlKey || e.metaKey || e.altKey || isTyping(e.target)) return null;
  switch (e.key) {
    case "ArrowUp":
      return { dx: 0, dy: -0.2 };
    case "ArrowDown":
      return { dx: 0, dy: 0.2 };
    case "PageUp":
      return { dx: 0, dy: -0.8 };
    case "PageDown":
      return { dx: 0, dy: 0.8 };
    case "ArrowLeft":
      return e.shiftKey ? { dx: -0.2, dy: 0 } : null; // alone: previous beat
    case "ArrowRight":
      return e.shiftKey ? { dx: 0.2, dy: 0 } : null;
    case "+":
    case "=":
      return { dx: 0, dy: 0, zoom: 1.25 };
    case "-":
    case "_":
      return { dx: 0, dy: 0, zoom: 0.8 };
    default:
      return null;
  }
}
