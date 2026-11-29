import { describe, expect, it } from "vitest";

import { apiPath, fetchApiStatus, statusLabel } from "./api";

function fakeFetch(status: number, body: unknown): typeof fetch {
  return (async () => new Response(JSON.stringify(body), { status })) as typeof fetch;
}

describe("api helpers", () => {
  it("builds same-origin /api paths", () => {
    expect(apiPath("health")).toBe("/api/health");
    expect(apiPath("/health")).toBe("/api/health");
  });

  it("reports ok when the API answers ok", async () => {
    expect(await fetchApiStatus(fakeFetch(200, { status: "ok" }))).toBe("ok");
  });

  it("reports down on errors", async () => {
    expect(await fetchApiStatus(fakeFetch(502, {}))).toBe("down");
    const failing = (async () => {
      throw new TypeError("network");
    }) as typeof fetch;
    expect(await fetchApiStatus(failing)).toBe("down");
  });

  it("labels the status in French", () => {
    expect(statusLabel("ok")).toBe("API : ok");
  });
});
