// Keyboard shortcuts of the lesson screen: space (play / pause, or "Suivant" in step mode),
// left and right arrows (previous / next beat), F (full screen), S (subtitles).

export type KeyAction = "toggle" | "prev" | "next" | "fullscreen" | "subtitles";

export interface KeyLike {
  key: string;
  ctrlKey?: boolean;
  metaKey?: boolean;
  altKey?: boolean;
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
    default:
      return null;
  }
}
