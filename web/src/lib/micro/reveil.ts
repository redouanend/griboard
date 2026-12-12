// STT1 (review R2, I1): the student starts speaking → the lesson's voice is woken at once
// (`POST /generation/fil/{id}/voix/reveil`: its connection opened, nothing said nor billed),
// not only when the intervention is decided (1.4 to 2.8 s later). Fired by the voice
// detection of the stream, or by the first provisional words of the browser's recognition;
// once every WAKE_EVERY_MS at most.
export const WAKE_EVERY_MS = 5000;

let wake: (() => void) | null = null;
let last = -Infinity;

/** The lesson's wake (null: none). */
export function setWake(fn: (() => void) | null) {
  wake = fn;
  last = -Infinity;
}

/** A voice or the first words heard: the voice is woken (throttled). */
export function speechStarted(now = Date.now()) {
  if (!wake || now - last < WAKE_EVERY_MS) return;
  last = now;
  wake();
}

/** The wake of a lesson from the API (never awaited, never an error shown). */
export const apiWake = (sessionId: string, fetcher: typeof fetch = (...a) => fetch(...a)) => () =>
  void fetcher(`/api/generation/fil/${sessionId}/voix/reveil`, { method: "POST" }).catch(() => undefined);
