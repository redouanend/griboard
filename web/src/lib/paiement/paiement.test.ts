import { describe, expect, it, vi } from "vitest";

import { checkout, paymentReturn, portal, waitFor, withoutPayment } from "./paiement";

const answer = (status: number, body: unknown) => vi.fn(async () => new Response(JSON.stringify(body), { status })) as unknown as typeof fetch;

describe("payment (B0c)", () => {
  it("opens the Checkout of the offer, with the student box and the way back", async () => {
    const fetcher = answer(200, { url: "https://checkout.stripe.com/c/pay/cs_test_x" });
    const out = await checkout("etudiant", "/tableaux", true, fetcher);
    expect(out).toEqual({ ok: true, url: "https://checkout.stripe.com/c/pay/cs_test_x", message: "" });
    const [path, init] = (fetcher as unknown as ReturnType<typeof vi.fn>).mock.calls[0] as [string, RequestInit];
    expect(path).toBe("/api/paiement/checkout");
    expect(JSON.parse(String(init.body))).toEqual({ offre: "etudiant", etudiant: true, suite: "/tableaux", cgv: true });
  });

  it("says why it is refused, never goes to an address that is not one", async () => {
    expect(await checkout("pass", "/", false, answer(409, { detail: "Ton Pass révision est encore en cours.", code: "pass" }))).toEqual({
      ok: false,
      url: "",
      message: "Ton Pass révision est encore en cours.",
      code: "pass",
    });
    expect((await portal("/", answer(200, { url: "javascript:alert(1)" }))).ok).toBe(false);
    const down = vi.fn(async () => {
      throw new Error("x");
    }) as unknown as typeof fetch;
    expect((await portal("/", down)).message).toContain("réessaie");
  });

  it("reads the return of Stripe and removes it from the address", () => {
    expect(paymentReturn("?paiement=ok")).toBe("ok");
    expect(paymentReturn("?paiement=annule&x=1")).toBe("annule");
    expect(paymentReturn("?paiement=autre")).toBe("");
    expect(withoutPayment({ pathname: "/", search: "?x=1&paiement=ok", hash: "" })).toBe("/?x=1");
    expect(withoutPayment({ pathname: "/tableaux", search: "?paiement=ok", hash: "#a" })).toBe("/tableaux#a");
  });

  it("asks again until the offer shows", async () => {
    let n = 0;
    const sleep = vi.fn(async () => {});
    expect(await waitFor(async () => ++n === 3, 5, 10, sleep)).toBe(true);
    expect(sleep).toHaveBeenCalledTimes(2);
    expect(await waitFor(async () => false, 3, 10, sleep)).toBe(false);
  });
});
