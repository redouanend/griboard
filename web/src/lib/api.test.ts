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

describe("readJson (B0g: an answer that is not JSON)", () => {
  it("reads JSON, and gives null for a bare error page instead of throwing", async () => {
    const { readJson, unreachableText } = await import("./api");
    expect(await readJson(new Response('{"a":1}', { headers: { "content-type": "application/json" } }))).toEqual({ a: 1 });
    expect(await readJson(new Response("Internal Server Error", { status: 500 }))).toBeNull();
    expect(await readJson(new Response("<html>502</html>", { status: 502 }))).toBeNull();
    expect(await readJson(new Response("", { status: 200 }))).toBeNull();
    expect(unreachableText(500)).toContain("ne répond pas");
    expect(unreachableText(500)).not.toContain("JSON");
  });
});
