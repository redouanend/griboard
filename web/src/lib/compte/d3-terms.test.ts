// D3: a start or « Mon examen » refused for CGU not accepted (409 `cgu`): the window is asked,
// then the call is tried again once.
import { describe, expect, it, vi } from "vitest";

import { askTerms, onTermsAsked, termsRefused, withTerms } from "./terms";

const json = (status: number, body: object) => new Response(JSON.stringify(body), { status, headers: { "content-type": "application/json" } });

describe("D3: the CGU asked by the API", () => {
  it("only a 409 with the code « cgu » is the refusal of the CGU (the response is still readable)", async () => {
    const res = json(409, { code: "cgu", detail: "Les CGU ont changé" });
    expect(await termsRefused(res)).toBe(true);
    expect((await res.json()).code).toBe("cgu");
    expect(await termsRefused(json(409, { detail: "Une leçon est déjà en cours" }))).toBe(false);
    expect(await termsRefused(json(401, { code: "cgu" }))).toBe(false);
    expect(await termsRefused(json(200, {}))).toBe(false);
  });

  it("asks the window then calls again once; refused once more: the second answer is kept", async () => {
    const call = vi.fn().mockResolvedValueOnce(json(409, { code: "cgu" })).mockResolvedValueOnce(json(200, { ok: 1 }));
    const ask = vi.fn().mockResolvedValue(true);
    const res = await withTerms(call, ask);
    expect(res.status).toBe(200);
    expect(call).toHaveBeenCalledTimes(2);
    expect(ask).toHaveBeenCalledTimes(1);
  });

  it("no window to open: the refusal goes on as it is, never a second call", async () => {
    const call = vi.fn().mockResolvedValue(json(409, { code: "cgu" }));
    const res = await withTerms(call);
    expect(res.status).toBe(409);
    expect(call).toHaveBeenCalledTimes(1);
  });

  it("an accepted call is never held", async () => {
    const ask = vi.fn();
    expect((await withTerms(() => Promise.resolve(json(200, {})), ask)).status).toBe(200);
    expect(ask).not.toHaveBeenCalled();
  });

  it("the window mounted answers the asks; unmounted, nothing waits", async () => {
    const off = onTermsAsked(() => Promise.resolve(true));
    expect(await askTerms()).toBe(true);
    off();
    expect(await askTerms()).toBe(false);
  });
});
