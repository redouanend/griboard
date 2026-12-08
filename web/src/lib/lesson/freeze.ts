// S13n: a 4th way for a lesson to stop: the page freezes (a loop that never ends in the browser,
// seen once in a real lesson after step 1). A worker, which keeps running when the page's main
// thread is blocked, writes it in the API log with what the page was doing; the page writes in
// the console how long it was frozen once it answers again.

export const FREEZE_MS = 4000; // no sign of life from the page for this long: a freeze

const WORKER = `
let last = Date.now(), info = "", url = "", told = false;
onmessage = (e) => { last = Date.now(); info = e.data.info; url = e.data.url; told = false; };
setInterval(() => {
  if (told || !url || Date.now() - last < ${FREEZE_MS}) return;
  told = true;
  fetch(url, { method: "POST", headers: { "content-type": "application/json" },
    body: JSON.stringify({ kind: "gel", reason: "page figée depuis " + Math.round((Date.now() - last) / 1000) + " s ; " + info, step: "" }) }).catch(() => {});
}, 1000);
`;

/** Starts watching; `info()` says what the page is doing (step, beat, status). Returns the stop. */
export function watchFreeze(lessonId: string, info: () => string): () => void {
  if (typeof window === "undefined" || typeof Worker === "undefined") return () => undefined;
  let worker: Worker | null = null;
  try {
    worker = new Worker(URL.createObjectURL(new Blob([WORKER], { type: "text/javascript" })));
  } catch {
    worker = null; // a worker refused (policy): the console line below still says it
  }
  const url = `${window.location.origin}/api/generation/fil/${encodeURIComponent(lessonId)}/incident`;
  let last = performance.now();
  const beat = () => {
    const now = performance.now();
    if (now - last > FREEZE_MS && !document.hidden) console.warn(`[griboard] page figée ${Math.round(now - last)} ms (${info()})`);
    last = now;
    // a hidden tab's timers are slowed down by the browser: never taken for a freeze
    worker?.postMessage({ info: info().slice(0, 300), url: document.hidden ? "" : url });
  };
  beat();
  const id = window.setInterval(beat, 500);
  // S13ze: what ran during a long frame (Chrome), named in the console and in the API log:
  // the page frozen 4.5 s at the opening (08/12) gave only its duration, never its cause
  let frames: PerformanceObserver | null = null;
  try {
    frames = new PerformanceObserver((list) => {
      for (const entry of list.getEntries() as unknown as LongFrame[]) {
        if (entry.duration < LONG_FRAME_MS || document.hidden) continue;
        const reason = `image longue ${Math.round(entry.duration)} ms : ${longFrameCause(entry)} ; ${info()}`;
        console.warn(`[griboard] ${reason}`);
        void fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ kind: "gel", reason: reason.slice(0, 500), step: "" }) }).catch(() => undefined);
      }
    });
    frames.observe({ type: "long-animation-frame", buffered: true });
  } catch {
    frames = null; // not Chrome: the duration alone is logged (above)
  }
  return () => {
    window.clearInterval(id);
    worker?.terminate();
    frames?.disconnect();
  };
}

export const LONG_FRAME_MS = 1000; // a frame this long is named with what ran in it
export const SLOW_MS = 250; // a synchronous call this long is named in the console

export interface LongFrame {
  duration: number;
  blockingDuration?: number;
  scripts?: { duration: number; invoker?: string; sourceFunctionName?: string; sourceURL?: string; forcedStyleAndLayoutDuration?: number }[];
}

/** S13ze: the scripts of a long frame, the longest first: « newContext (interrupt.ts) 4200 ms ».
 * No script at all: the time went elsewhere (the browser itself, the system, another process). */
export function longFrameCause(entry: LongFrame): string {
  const scripts = [...(entry.scripts ?? [])].sort((a, b) => b.duration - a.duration).slice(0, 3);
  if (!scripts.length) return "aucun script (navigateur ou système occupé)";
  return scripts
    .map((sc) => {
      const file = (sc.sourceURL ?? "").split(/[?#]/)[0].split("/").pop() ?? "";
      const layout = (sc.forcedStyleAndLayoutDuration ?? 0) >= 50 ? `, dont mise en page ${Math.round(sc.forcedStyleAndLayoutDuration ?? 0)} ms` : "";
      return `${sc.sourceFunctionName || sc.invoker || "script"}${file ? ` (${file})` : ""} ${Math.round(sc.duration)} ms${layout}`;
    })
    .join(" ; ");
}

/** S13ze: a synchronous call of the browser that may block the page (an audio context opened
 * on a slow device): run, and named in the console when it took SLOW_MS or more. */
export function timed<T>(what: string, run: () => T, now: () => number = () => performance.now(), warn: (line: string) => void = (line) => console.warn(line)): T {
  const t0 = now();
  try {
    return run();
  } finally {
    const took = now() - t0;
    if (took >= SLOW_MS) warn(`[griboard] lent : ${what} ${Math.round(took)} ms`);
  }
}
