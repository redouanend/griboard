// R14 (retour 82): a passing failure (5xx of the proxy or the API, network cut) of a call the
// lesson can do without is tried again twice; still failing, it never stops the lesson.
import { afterEach, describe, expect, it, vi } from "vitest";

import { reportTime } from "../temps/temps";
import { fetchAgain, sendSoft, SOFT_WAITS_MS } from "./retry";
import { reportStop } from "./stop";

const reply = (status: number, body: unknown = {}) => new Response(JSON.stringify(body), { status });
const noWait = { waits: [0, 0] };

describe("R14: tried again twice, then the lesson goes on", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("two short waits", () => {
    expect(SOFT_WAITS_MS).toHaveLength(2);
    expect(Math.max(...SOFT_WAITS_MS)).toBeLessThanOrEqual(1000);
  });

  it("a 500 then an answer: the answer", async () => {
    const run = vi.fn().mockResolvedValueOnce(reply(500)).mockResolvedValueOnce(reply(200, { type: "voice" }));
    const tries: number[] = [];
    const res = await fetchAgain(run, { ...noWait, onRetry: (_r, n) => tries.push(n) });
    expect(res.status).toBe(200);
    expect(run).toHaveBeenCalledTimes(2);
    expect(tries).toEqual([1]);
  });

  it("three 500: the last answer is given back (never thrown), after 3 tries", async () => {
    const run = vi.fn(async () => reply(500));
    const res = await fetchAgain(run, noWait);
    expect(res.status).toBe(500);
    expect(run).toHaveBeenCalledTimes(3);
  });

  it("a network cut then an answer; a refusal (4xx) is final at once", async () => {
    const cut = vi.fn().mockRejectedValueOnce(new TypeError("Failed to fetch")).mockResolvedValueOnce(reply(200));
    expect((await fetchAgain(cut, noWait)).status).toBe(200);
    const refused = vi.fn(async () => reply(404));
    expect((await fetchAgain(refused, noWait)).status).toBe(404);
    expect(refused).toHaveBeenCalledTimes(1);
  });

  it("an aborted call is never tried again", async () => {
    const abort = Object.assign(new Error("aborted"), { name: "AbortError" });
    const run = vi.fn(async () => {
      throw abort;
    });
    await expect(fetchAgain(run, noWait)).rejects.toBe(abort);
    expect(run).toHaveBeenCalledTimes(1);
  });

  it("the reports (start, incident) never throw, even when the network is gone", async () => {
    const gone = vi.fn(async () => {
      throw new TypeError("Failed to fetch");
    });
    vi.useFakeTimers(); // T2: the real waits (300 + 900 ms) are never waited
    const sent = sendSoft("/api/generation/fil/x/depart", { quoi: "mot" }, gone as unknown as typeof fetch);
    await vi.runAllTimersAsync();
    await expect(sent).resolves.toBeNull();
    expect(gone).toHaveBeenCalledTimes(3);
  });

  it("an incident is sent again after a 500", async () => {
    const f = vi.fn().mockResolvedValueOnce(reply(500)).mockResolvedValueOnce(new Response(null, { status: 204 }));
    const warn = vi.spyOn(console, "warn").mockImplementation(() => undefined);
    vi.useFakeTimers();
    reportStop("L1", { kind: "echec", reason: "x" }, f as unknown as typeof fetch);
    await vi.waitFor(() => expect(f).toHaveBeenCalledTimes(2), { timeout: 2000 });
    warn.mockRestore();
  });

  it("the minutes of the lesson are sent again after a 502 of the proxy", async () => {
    const f = vi.fn().mockResolvedValueOnce(reply(502)).mockResolvedValueOnce(reply(200, { comptes: true, minutes: 4, lecons: 0 }));
    vi.useFakeTimers();
    const sent = reportTime("abc", [{ ms: 1000, vitesse: 1, etat: "actif" }], f as unknown as typeof fetch);
    await vi.runAllTimersAsync();
    const got = await sent;
    expect(got?.minutes).toBe(4);
    expect(f).toHaveBeenCalledTimes(2);
  });
});
