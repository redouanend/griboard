// S13k2: the e2e never pay. `playwright.config.ts` reuses an API that already runs
// (`reuseExistingServer`), which may be the developer's own, started with the real keys of
// `.env`. Before any test, `/health` must say that every provider is simulated; otherwise the
// run stops with a clear message. Pure functions, tested by vitest (src/lib/e2e-guard.test.ts).

export const API_HEALTH = `http://localhost:${process.env.PW_API_PORT ?? 8000}/health`;

export const PAID_API =
  "Ferme ton API : elle utilise les vrais fournisseurs. " +
  "Les tests e2e ne paient jamais : arrête le serveur du port 8000 (Playwright relancera une API simulée), " +
  "ou lance-le avec LLM_PROVIDER=simule, TTS_PROVIDER=fake, STT_PROVIDER=fake, LIVE_ENABLED=false, " +
  "EMAIL_PROVIDER=fake, GOOGLE_OAUTH_PROVIDER=fake et STRIPE_PROVIDER=fake.";

/** The message that stops the run, or "" when the API is simulated. `health`: the body of
 * GET /health. An API that does not say its providers (older code) is refused too. */
export function paidApiMessage(health: unknown): string {
  const body = (health ?? {}) as { simulated?: unknown; providers?: unknown };
  if (body.simulated === true) return "";
  const providers = body.providers && typeof body.providers === "object" ? (body.providers as Record<string, unknown>) : null;
  const named = providers
    ? Object.entries(providers).map(([kind, name]) => `${kind}=${String(name)}`).join(", ")
    : "fournisseurs non annoncés par /health";
  return `${PAID_API} (API en marche : ${named})`;
}

/** Throws when the API that answers is not simulated (or does not answer). */
export async function assertSimulatedApi(fetcher: typeof fetch = fetch, url = API_HEALTH): Promise<void> {
  let health: unknown;
  try {
    const res = await fetcher(url, { cache: "no-store" });
    if (!res.ok) throw new Error(String(res.status));
    health = await res.json();
  } catch (err) {
    throw new Error(`L'API ne répond pas sur ${url} (${err instanceof Error ? err.message : "erreur"}) : les tests e2e ne peuvent pas vérifier qu'elle est simulée.`);
  }
  const message = paidApiMessage(health);
  if (message) throw new Error(message);
}
