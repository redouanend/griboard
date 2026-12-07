// S13n: why a lesson « au fil » stopped (« Gribou n'a pas pu finir ce tableau »): one of three
// cases, with its exact reason, shown on the card, written in the console and in the API log.

export type StopKind = "echec" | "preparation" | "delai";

export interface StopReason {
  kind: StopKind;
  reason: string; // the exact text: the API's reason, the preparation's error, the delay
  step?: string; // the step played when it stopped
}

const LABEL: Record<StopKind, string> = {
  echec: "l'étape suivante n'a pas pu être écrite",
  preparation: "la mise en page de la suite a échoué",
  delai: "la suite n'est pas arrivée à temps",
};

/** The error of a failed /scenario/preparer: its HTTP code and the validator's first problem. */
export function prepErrorText(status: number, body: unknown): string {
  const b = (body ?? {}) as { detail?: unknown; errors?: { msg?: string; step?: string }[] };
  const first = Array.isArray(b.errors) && b.errors.length ? b.errors[0] : null;
  const what = first ? `${first.step ? `${first.step} : ` : ""}${first.msg ?? ""}` : typeof b.detail === "string" ? b.detail : "réponse sans mise en page";
  return `préparation ${status} : ${what}`;
}

/** The delay that stopped the lesson. */
export const delayText = (ms: number): string => `délai dépassé : ${Math.round(ms / 1000)} s`;

/** The short line of the card (`full`: the whole reason, ?dev=1). */
export function stopLine(r: StopReason, full = false): string {
  const reason = full || r.reason.length <= 90 ? r.reason : `${r.reason.slice(0, 88)}…`;
  return `${LABEL[r.kind]}${r.step ? ` (après ${r.step})` : ""} — ${reason}`;
}

/** Console and API log (never blocks; a failure to report is ignored). */
export function reportStop(lessonId: string | undefined, r: StopReason, post: typeof fetch = fetch): void {
  console.warn(`[griboard] leçon arrêtée (${r.kind})${r.step ? ` après ${r.step}` : ""} : ${r.reason}`);
  if (!lessonId) return;
  void post(`/api/generation/fil/${encodeURIComponent(lessonId)}/incident`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ kind: r.kind, reason: r.reason.slice(0, 500), step: (r.step ?? "").slice(0, 40) }),
  }).catch(() => undefined);
}

/** S13z: a passing failure of the next step, tried again unseen: kept in the console and the
 * API log (kind `relance`), never shown. */
export function reportRetry(lessonId: string, reason: string, step: string, post: typeof fetch = fetch): void {
  console.warn(`[griboard] étape après ${step} : nouvel essai (${reason})`);
  void post(`/api/generation/fil/${encodeURIComponent(lessonId)}/incident`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify({ kind: "relance", reason: reason.slice(0, 500), step: step.slice(0, 40) }),
  }).catch(() => undefined);
}
