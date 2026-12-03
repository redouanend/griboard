// S13e: the student leaves the lesson (another tab, another page, the window minimised): the
// lesson pauses and every sound stops (voice, felt pen, Gribou), the microphone is released.

type Target = Pick<Document, "addEventListener" | "removeEventListener" | "visibilityState">;
type Win = Pick<Window, "addEventListener" | "removeEventListener">;

/** Calls `away` when the page is hidden or left (`visibilitychange` to hidden, `pagehide`);
 * returns the function that stops listening. */
export function onAway(away: () => void, doc: Target = document, win: Win = window): () => void {
  const onVisibility = () => {
    if (doc.visibilityState === "hidden") away();
  };
  doc.addEventListener("visibilitychange", onVisibility);
  win.addEventListener("pagehide", away);
  return () => {
    doc.removeEventListener("visibilitychange", onVisibility);
    win.removeEventListener("pagehide", away);
  };
}

/** True when the page is not shown (no sound may start then). */
export function pageHidden(doc: Pick<Document, "visibilityState"> | undefined = typeof document === "undefined" ? undefined : document): boolean {
  return doc?.visibilityState === "hidden";
}
