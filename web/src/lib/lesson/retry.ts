// S13z: a passing failure of « the next step » (HTTP 500 of the API or of the dev proxy, network
// cut, a step the model failed to write) is tried again once, without a word: the step is asked
// ahead of time, so the student does not wait. The card « Gribou n'a pas pu finir ce tableau »
// only comes after two failures in a row. A refusal (4xx: unknown lesson, out of date) is final.

export const RETRY_WAIT_MS = 800;

type Out = Record<string, unknown>;

/** A failure worth another try: an error answer that is not a refusal of the request. */
export function passing(out: Out): boolean {
  if (out.type !== "error") return false;
  const status = typeof out.status === "number" ? out.status : 0;
  return !(status >= 400 && status < 500);
}

/** `run()` once more after a passing failure (thrown or answered); `onRetry`: told of it (log). */
export async function twice(run: () => Promise<Out>, opts: { wait?: number; onRetry?: (reason: string) => void } = {}): Promise<Out> {
  let first: Out;
  try {
    first = await run();
  } catch (e) {
    first = { type: "error", reason: (e as Error).message || "réseau" };
  }
  if (!passing(first)) return first;
  opts.onRetry?.(String(first.reason ?? "erreur"));
  await new Promise((r) => setTimeout(r, opts.wait ?? RETRY_WAIT_MS));
  return run();
}

// R14 (retour 82): a 500 of the dev proxy or of the API, or a network cut, on a call that the
// lesson can do without (a voice, a layout, the reports of the start, of an incident, of the
// minutes) is tried again twice, after a short delay; still failing, the lesson goes on without
// it (a voice: subtitles only for that time). Only a refusal (4xx) is final at once.
export const SOFT_WAITS_MS = [300, 900];

/** A Response worth another try: a server error or a gateway's (5xx). */
export const passingStatus = (status: number): boolean => status >= 500;

const aborted = (e: unknown): boolean => (e as { name?: string } | null)?.name === "AbortError";
const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** `run()` (a fetch), tried again after a 5xx or a network error (never after an abort): the
 * last Response, or the last error thrown. `onRetry`: told of each new try (log). */
export async function fetchAgain(
  run: () => Promise<Response>,
  opts: { waits?: number[]; onRetry?: (reason: string, n: number) => void } = {},
): Promise<Response> {
  const waits = opts.waits ?? SOFT_WAITS_MS;
  for (let n = 0; ; n++) {
    let reason = "";
    try {
      const res = await run();
      if (!passingStatus(res.status) || n >= waits.length) return res;
      reason = `erreur ${res.status}`;
    } catch (e) {
      if (aborted(e) || n >= waits.length) throw e;
      reason = (e as Error).message || "réseau";
    }
    opts.onRetry?.(reason, n + 1);
    await sleep(waits[n]);
  }
}

/** A POST the lesson does without (reports): sent, tried again twice on a passing failure,
 * never thrown. */
export function sendSoft(url: string, body: object, fetcher: typeof fetch = fetch, opts: { keepalive?: boolean } = {}): Promise<Response | null> {
  return fetchAgain(() =>
    fetcher(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body), ...(opts.keepalive ? { keepalive: true } : {}) }),
  ).catch(() => null);
}
