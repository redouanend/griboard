// A2: the reminders by e-mail: the account switch, the one-click unsubscribe by token, the
// field `rappels` of /auth/moi, and the paragraph of the privacy policy.
import { createElement, Fragment } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";

import { readMe, remindersByToken, saveReminders } from "@/lib/compte/account";
import { legalBody, NO_FACTS, versionLine } from "@/lib/legal/texts";

const ok = (body: unknown = {}) => new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } });

describe("A2 reminders", () => {
  it("reads the switch from /auth/moi (absent: nothing said)", () => {
    const base = { comptes: true, connecte: true, eleve: { id: "s", email: "a@b.fr", nom: null, age: null } };
    expect(readMe({ ...base, eleve: { ...base.eleve, rappels: false } }).eleve?.rappels).toBe(false);
    expect(readMe({ ...base, eleve: { ...base.eleve, rappels: true } }).eleve?.rappels).toBe(true);
    expect(readMe(base).eleve?.rappels).toBeUndefined();
  });

  it("the switch posts { actif } to /compte/rappels", async () => {
    const fetcher = vi.fn(async () => ok({ rappels: false }));
    expect((await saveReminders(false, fetcher as unknown as typeof fetch)).ok).toBe(true);
    const [url, init] = fetcher.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toMatch(/compte\/rappels$/);
    expect(init.method).toBe("POST");
    expect(JSON.parse(String(init.body))).toEqual({ actif: false });
  });

  it("the token goes in the address, without cookie; a refusal is said", async () => {
    const fetcher = vi.fn(async () => ok({ rappels: false }));
    await remindersByToken("abc.d+e/f", false, fetcher as unknown as typeof fetch);
    const [url, init] = fetcher.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toMatch(/rappels\/desinscription\?jeton=abc\.d%2Be%2Ff$/);
    expect(init.method).toBe("POST");
    expect(init.credentials).toBe("omit");
    await remindersByToken("x", true, fetcher as unknown as typeof fetch);
    expect((fetcher.mock.calls[1] as unknown as [string])[0]).toMatch(/rappels\/reinscription\?jeton=x$/);
    const refused = vi.fn(async () => new Response(JSON.stringify({ detail: "Ce lien n'est pas valide." }), { status: 400 }));
    expect(await remindersByToken("x", false, refused as unknown as typeof fetch)).toEqual({ ok: false, message: "Ce lien n'est pas valide." });
  });

  it("the privacy policy says which reminders, how often, how to stop them (version 6)", () => {
    expect(versionLine("confidentialite")).toBe("Version 7 du 19 décembre 2026");
    const html = renderToStaticMarkup(createElement(Fragment, null, ...legalBody("confidentialite", NO_FACTS)));
    expect(html).toContain('id="rappels"');
    expect(html).toContain("Tes minutes sont revenues");
    expect(html).toContain("Reprends où tu t");
    expect(html).toContain("Au plus un rappel tous les 3 jours, et deux par semaine.");
    expect(html).toContain("Me désinscrire en un clic");
    expect(html).toContain("Recevoir des rappels");
  });
});
