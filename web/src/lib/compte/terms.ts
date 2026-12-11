// D3 (DECISIONS 11/12 02 h 15): the CGU of this version are needed to start a lesson
// (POST /generation/fil) and for the page « Mon examen » (POST /examen…): the API answers 409
// `cgu` until they are accepted by the account. The call then asks the window « Les CGU ont
// changé » (TermsGate, wherever it is mounted) and, once « J'accepte », tries again once.
// No window mounted on the page: nothing is awaited (the refusal goes on as any error).

type Asker = () => Promise<boolean>;

let asker: Asker | null = null;

/** TermsGate mounts here the way to open its window (the last one mounted wins). */
export function onTermsAsked(open: Asker): () => void {
  asker = open;
  return () => {
    if (asker === open) asker = null;
  };
}

/** Opens « Les CGU ont changé »; true once accepted, false when no window can be opened. */
export function askTerms(): Promise<boolean> {
  return asker ? asker() : Promise.resolve(false);
}

/** The refusal of the API for CGU not accepted (409, code `cgu`); the response is not used up. */
export async function termsRefused(res: Response): Promise<boolean> {
  if (res.status !== 409) return false;
  const body = (await res.clone().json().catch(() => null)) as { code?: unknown } | null;
  return body?.code === "cgu";
}

/** `call`, and once more after « J'accepte » when the API asked for the CGU first. */
export async function withTerms(call: () => Promise<Response>, ask: () => Promise<boolean> = askTerms): Promise<Response> {
  const res = await call();
  if (!(await termsRefused(res))) return res;
  return (await ask()) ? call() : res;
}
