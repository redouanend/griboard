// S13zf (decision of 08/12, replaces S13e): a hidden tab no longer pauses the lesson: it goes
// on, voice included (the player ticks on a timer while the page is hidden, the felt-pen noise is
// cut). Only a page left (`pagehide`) stops every sound and releases the microphone.

type Target = Pick<Document, "addEventListener" | "removeEventListener" | "visibilityState">;
type Win = Pick<Window, "addEventListener" | "removeEventListener">;

/** Calls `away` when the page is left (`pagehide`), not when its tab is hidden; returns the
 * function that stops listening. */
export function onAway(away: () => void, win: Win = window): () => void {
  win.addEventListener("pagehide", away);
  return () => win.removeEventListener("pagehide", away);
}

/** Calls `change(hidden)` each time the tab is hidden or shown again; returns the function that
 * stops listening. */
export function onVisibility(change: (hidden: boolean) => void, doc: Target = document): () => void {
  const on = () => change(doc.visibilityState === "hidden");
  doc.addEventListener("visibilitychange", on);
  return () => doc.removeEventListener("visibilitychange", on);
}

/** S13zf: the next tick of the player. A hidden page gets no animation frame: a timer keeps the
 * lesson (and its voice) going; the frame or timer pending is replaced when the tab is hidden
 * or shown. Returns the function that cancels it. */
export const HIDDEN_TICK_MS = 200; // the browser may slow it down to 1 s in a hidden tab
export function nextTick(tick: (now: number) => void, doc: Target = document, w: Pick<Window, "requestAnimationFrame" | "cancelAnimationFrame" | "setTimeout" | "clearTimeout"> = window): () => void {
  let cancel = () => {};
  let fired = false;
  const run = (now: number) => {
    if (fired) return;
    fired = true;
    doc.removeEventListener("visibilitychange", plan);
    tick(now);
  };
  function plan() {
    cancel();
    if (doc.visibilityState === "hidden") {
      const id = w.setTimeout(() => run(performance.now()), HIDDEN_TICK_MS);
      cancel = () => w.clearTimeout(id);
    } else {
      const id = w.requestAnimationFrame(run);
      cancel = () => w.cancelAnimationFrame(id);
    }
  }
  doc.addEventListener("visibilitychange", plan);
  plan();
  return () => {
    fired = true;
    cancel();
    doc.removeEventListener("visibilitychange", plan);
  };
}

/** True when the page is not shown (no sound may start then). */
export function pageHidden(doc: Pick<Document, "visibilityState"> | undefined = typeof document === "undefined" ? undefined : document): boolean {
  return doc?.visibilityState === "hidden";
}
