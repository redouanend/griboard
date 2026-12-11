// D2: the CGU version 3, accepted once more by an account of an older version (no network).
import { describe, expect, it } from "vitest";

import { nameToAsk } from "@/components/compte/FirstNameDialog";
import { termsToAccept } from "@/components/compte/TermsGate";
import { LEGAL_NUMBER, LEGAL_VERSION } from "@/lib/legal/texts";

import { acceptTerms, readMe } from "./account";

const raw = (eleve: Record<string, unknown>) => ({ comptes: true, connecte: true, eleve: { id: "a", email: "e@x.fr", nom: null, ...eleve } });

describe("D2: « Les CGU ont changé »", () => {
  it("reads the flag of the API, and asks the CGU before the first name", () => {
    const me = readMe(raw({ cgu_a_accepter: true, prenom_a_demander: true }));
    expect(me.eleve?.cgu_a_accepter).toBe(true);
    expect(termsToAccept(me)).toBe(true);
    expect(nameToAsk(me)).toBe(false); // never two windows at once
    const after = readMe(raw({ prenom_a_demander: true }));
    expect(termsToAccept(after)).toBe(false);
    expect(nameToAsk(after)).toBe(true);
    expect(termsToAccept(readMe({ comptes: true, connecte: false, eleve: null }))).toBe(false);
  });

  it("sends the version read, and says a refusal", async () => {
    expect(LEGAL_VERSION).toBe("2026-12-11-v4");
    expect(LEGAL_NUMBER).toBe(4);
    const seen: { url: string; body: unknown }[] = [];
    const ok = (async (url: string, init: RequestInit) => {
      seen.push({ url, body: JSON.parse(String(init.body)) });
      return new Response(JSON.stringify({ version: LEGAL_VERSION }), { status: 200 });
    }) as unknown as typeof fetch;
    expect((await acceptTerms(LEGAL_VERSION, ok)).ok).toBe(true);
    expect(seen[0].url).toMatch(/compte\/cgu$/);
    expect(seen[0].body).toEqual({ version: LEGAL_VERSION });
    const old = (async () => new Response(JSON.stringify({ detail: "Les CGU ont encore changé : recharge la page pour lire la dernière version." }), { status: 409 })) as unknown as typeof fetch;
    const out = await acceptTerms("2026-12-10", old);
    expect(out.ok).toBe(false);
    expect(out.message).toContain("recharge la page");
  });
});
