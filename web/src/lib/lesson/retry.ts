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
