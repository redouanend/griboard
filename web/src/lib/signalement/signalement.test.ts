import { describe, expect, it, vi } from "vitest";

import { REPORT_SENT, reportBody, sendReport } from "./signalement";

const ctx = { lesson: "t1", board: "Le cône", step: "s2" };
const answer = (status: number, body: unknown) => vi.fn(async () => new Response(JSON.stringify(body), { status })) as unknown as typeof fetch;

describe("« Signaler un problème » (B0e)", () => {
  it("joins the lesson, its board and its step", async () => {
    const fetcher = answer(200, { envoye: true });
    expect(await sendReport("erreur", "  Le calcul est faux.  ", ctx, "/lecon/nouvelle", fetcher)).toEqual({ ok: true, message: REPORT_SENT });
    const [path, init] = (fetcher as unknown as ReturnType<typeof vi.fn>).mock.calls[0] as [string, RequestInit];
    expect(path).toBe("/api/signalements");
    expect(JSON.parse(String(init.body))).toEqual({ categorie: "erreur", texte: "Le calcul est faux.", lecon: "t1", tableau: "Le cône", etape: "s2", page: "/lecon/nouvelle" });
  });

  it("says the limit, the account, a network down", async () => {
    expect(await sendReport("bug", "x", ctx, "/", answer(429, { detail: "Tu as envoyé beaucoup de signalements.", code: "trop" })))
      .toEqual({ ok: false, message: "Tu as envoyé beaucoup de signalements.", code: "trop" });
    expect((await sendReport("bug", "x", ctx, "/", answer(401, {}))).code).toBe("compte");
    const down = vi.fn(async () => { throw new Error("x"); }) as unknown as typeof fetch;
    expect((await sendReport("bug", "x", ctx, "/", down)).message).toContain("réessaie");
  });

  it("cuts what is too long", () => {
    expect(reportBody("bug", "a".repeat(3000), { lesson: "l".repeat(50), board: "", step: "" }, "/").texte).toHaveLength(2000);
  });
});
