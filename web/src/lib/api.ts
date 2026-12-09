// Every call to the API goes through the same-origin /api prefix
// (Next rewrites in dev, Caddy in production): no API URL in components.
export const API_PREFIX = "/api";

export function apiPath(path: string): string {
  return `${API_PREFIX}/${path.replace(/^\/+/, "")}`;
}

export type ApiStatus = "loading" | "ok" | "down";

export async function fetchApiStatus(fetchFn: typeof fetch = fetch): Promise<ApiStatus> {
  try {
    const response = await fetchFn(apiPath("health"), { cache: "no-store" });
    if (!response.ok) return "down";
    const body = (await response.json()) as { status?: string };
    return body.status === "ok" ? "ok" : "down";
  } catch {
    return "down";
  }
}

export function statusLabel(status: ApiStatus): string {
  switch (status) {
    case "loading":
      return "API : vérification…";
    case "ok":
      return "API : ok";
    case "down":
      return "API : injoignable";
  }
}

/** B0g (test of 10/12: « Unexpected token 'I', "Internal S"... is not valid JSON »): the body
 * of an answer read as JSON only when it is JSON. A proxy (Next in dev while the API restarts,
 * Caddy) answers a bare « Internal Server Error » or an HTML page: null then, never a throw. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any -- as Response.json(): the caller checks
export async function readJson<T = any>(res: Response): Promise<T | null> {
  try {
    const text = await res.text();
    return text.trim() ? (JSON.parse(text) as T) : null;
  } catch {
    return null; // not JSON (a proxy's error page), or the body could not be read
  }
}

/** The line shown when an answer is not the one expected (no JSON, or an error status). */
export function unreachableText(status: number): string {
  return status >= 500 || status === 0
    ? `Griboard ne répond pas pour l'instant (erreur ${status}) : réessaie dans un instant.`
    : `Réponse inattendue de Griboard (erreur ${status}).`;
}
