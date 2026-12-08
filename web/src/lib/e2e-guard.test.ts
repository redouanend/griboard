// S13k2: the e2e refuse an API that would pay (web/e2e/guard.ts, used by Playwright's globalSetup).
import { describe, expect, it } from "vitest";

import { assertSimulatedApi, PAID_API, paidApiMessage } from "../../e2e/guard";

const answer = (body: unknown, ok = true) => (async () => ({ ok, status: ok ? 200 : 500, json: async () => body })) as unknown as typeof fetch;

describe("the e2e never pay", () => {
  it("accepts a simulated API", async () => {
    const health = { status: "ok", simulated: true, providers: { llm: "simule", tts: "fake", stt: "fake", live: "off" } };
    expect(paidApiMessage(health)).toBe("");
    await expect(assertSimulatedApi(answer(health))).resolves.toBeUndefined();
  });

  it("stops on an API with real providers, naming them and no secret", async () => {
    const health = { status: "ok", simulated: false, providers: { llm: "registre", tts: "registre", stt: "fake", live: "off" } };
    const message = paidApiMessage(health);
    expect(message).toContain("Ferme ton API : elle utilise les vrais fournisseurs");
    expect(message).toContain("llm=registre");
    await expect(assertSimulatedApi(answer(health))).rejects.toThrow(PAID_API);
  });

  it("stops on an API that does not say its providers (older code)", async () => {
    expect(paidApiMessage({ status: "ok" })).toContain("non annoncés");
    await expect(assertSimulatedApi(answer({ status: "ok" }))).rejects.toThrow("Ferme ton API");
  });

  it("stops when the API does not answer", async () => {
    await expect(assertSimulatedApi(answer({}, false))).rejects.toThrow("ne répond pas");
    const down = (async () => { throw new Error("ECONNREFUSED"); }) as unknown as typeof fetch;
    await expect(assertSimulatedApi(down)).rejects.toThrow("ECONNREFUSED");
  });
});
