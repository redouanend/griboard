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
  return () => {
    window.clearInterval(id);
    worker?.terminate();
  };
}
