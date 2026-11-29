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
