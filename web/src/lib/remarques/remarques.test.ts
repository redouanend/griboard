// BETA1: the bubble « Remarque »: Enter sends (Shift+Enter: a new line), Escape closes without
// sending, a click elsewhere keeps the draft, R ignored in a field; the body and its context.
import { describe, expect, it } from "vitest";

import { browserName, bubbleKey, bubbleStep, CLOSED, opensBubble, overlaps, placeBubble, placeButton, readBeta, remarkBody, REMARK_MAX, sendRemark, type RemarkWhere } from "./remarques";

const WHERE: RemarkWhere = { lesson: "L1", board: "Chute libre", step: "s2", beat: 1, part: "beat", moment: 65.43, tutor: "louise", mode: "exercise · interactif" };

describe("the bubble", () => {
  it("Enter sends, Shift+Enter makes a new line, Escape closes", () => {
    expect(bubbleKey({ key: "Enter" })).toBe("send");
    expect(bubbleKey({ key: "Enter", shiftKey: true })).toBeNull();
    expect(bubbleKey({ key: "Enter", isComposing: true })).toBeNull(); // an accent being typed
    expect(bubbleKey({ key: "Escape" })).toBe("close");
    expect(bubbleKey({ key: "a" })).toBeNull();
  });

  it("a click elsewhere closes and keeps the draft; Escape and sending empty it", () => {
    let b = bubbleStep(CLOSED, { kind: "open" });
    b = bubbleStep(b, { kind: "type", text: "Le schéma déborde" });
    b = bubbleStep(b, { kind: "outside" });
    expect(b).toEqual({ open: false, draft: "Le schéma déborde" });
    b = bubbleStep(b, { kind: "open" });
    expect(b).toEqual({ open: true, draft: "Le schéma déborde" }); // found again
    expect(bubbleStep(b, { kind: "escape" })).toEqual(CLOSED);
    expect(bubbleStep(b, { kind: "sent" })).toEqual(CLOSED);
    expect(bubbleStep(b, { kind: "type", text: "x".repeat(3000) }).draft).toHaveLength(REMARK_MAX);
  });

  it("R opens it, never while typing in a field nor with a modifier", () => {
    expect(opensBubble({ key: "r", target: { tagName: "DIV" } })).toBe(true);
    expect(opensBubble({ key: "R", target: { tagName: "BUTTON" } })).toBe(true);
    expect(opensBubble({ key: "r", target: { tagName: "TEXTAREA" } })).toBe(false);
    expect(opensBubble({ key: "r", target: { tagName: "input" } })).toBe(false);
    expect(opensBubble({ key: "r", target: { tagName: "DIV", isContentEditable: true } })).toBe(false);
    expect(opensBubble({ key: "r", ctrlKey: true })).toBe(false); // Ctrl+R reloads, as always
    expect(opensBubble({ key: "s" })).toBe(false);
  });
});

describe("the remark sent", () => {
  it("joins its context, never a capture", () => {
    const body = remarkBody("  Trop rapide  ", WHERE, "Chrome 131", "1440x900");
    expect(body).toEqual({
      texte: "Trop rapide", lecon: "L1", tableau: "Chute libre", etape: "s2", temps: 1, partie: "beat", moment: 65.4,
      tuteur: "louise", mode: "exercise · interactif", navigateur: "Chrome 131", ecran: "1440x900",
    });
    expect(remarkBody("x", { ...WHERE, beat: null, moment: Number.NaN }, "", "")).toMatchObject({ temps: null, moment: null });
  });

  it("names the browser shortly", () => {
    expect(browserName("Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")).toBe("Chrome 131");
    expect(browserName("Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/131.0 Safari/537.36 Edg/131.0")).toBe("Edge 131");
    expect(browserName("Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0")).toBe("Firefox 133");
    expect(browserName("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1) AppleWebKit/605.1.15 Version/18.1 Mobile/15E148 Safari/604.1")).toBe("Safari 18");
  });

  it("POST /remarques; the answers of the API in words", async () => {
    const seen: { url: string; body: unknown }[] = [];
    const ok = (async (url: string, init?: RequestInit) => {
      seen.push({ url, body: JSON.parse(String(init?.body)) });
      return new Response(JSON.stringify({ envoye: true }));
    }) as typeof fetch;
    expect(await sendRemark("Une remarque", WHERE, ok)).toEqual({ ok: true, message: "✓ Noté" });
    expect(seen[0].url).toBe("/api/remarques");
    expect(seen[0].body).toMatchObject({ texte: "Une remarque", etape: "s2", moment: 65.4 });
    const too = (async () => new Response(JSON.stringify({ detail: "Tu as envoyé beaucoup de remarques", code: "trop" }), { status: 429 })) as typeof fetch;
    expect(await sendRemark("x", WHERE, too)).toMatchObject({ ok: false, code: "trop" });
    const none = (async () => new Response("", { status: 401 })) as typeof fetch;
    expect(await sendRemark("x", WHERE, none)).toMatchObject({ ok: false, code: "compte" });
  });

  it("GET /beta says whether the button is shown", async () => {
    expect(await readBeta((async () => new Response(JSON.stringify({ remarques: true }))) as typeof fetch)).toBe(true);
    expect(await readBeta((async () => new Response(JSON.stringify({ remarques: false }))) as typeof fetch)).toBe(false);
    expect(await readBeta((async () => { throw new Error("down"); }) as typeof fetch)).toBe(false);
  });
});

describe("the place of the button and of the bubble", () => {
  const VIEW = { width: 1440, height: 900 };
  const pill = { left: 1268, top: 828, width: 152, height: 52 };

  it("the button sits just left of the playback pill, in the bottom band", () => {
    expect(placeButton(pill, { width: 100, height: 28 }, VIEW)).toEqual({ left: 1160, top: 840 });
    expect(placeButton(null, { width: 100, height: 28 }, VIEW)).toEqual({ left: 1328, top: 860 });
    // FIA1: the full bar of the controls (computer): above it, never over « Réglages »
    expect(placeButton(null, { width: 100, height: 28 }, VIEW, { left: 0, top: 848, width: 1440, height: 52 })).toEqual({ left: 1328, top: 812 });
    expect(placeButton(null, { width: 100, height: 28 }, VIEW, { left: 0, top: 848, width: 1440, height: 52 }, { left: 1300, top: 790, width: 120, height: 46 })).toEqual({ left: 1192, top: 812 });
  });

  it("the bubble goes above the button and climbs over what it would cover", () => {
    const button = { left: 1160, top: 840, width: 100, height: 28 };
    const size = { width: 320, height: 80 };
    expect(placeBubble(button, size, VIEW, [])).toEqual({ left: 940, top: 752 });
    const subtitle = { left: 300, top: 760, width: 900, height: 40 };
    const free = placeBubble(button, size, VIEW, [subtitle]);
    expect(overlaps({ ...free, ...size }, subtitle)).toBe(false);
    expect(free.top + size.height).toBeLessThanOrEqual(subtitle.top);
    // a phone in landscape: nothing free above the button, free further left
    const phoneView = { width: 844, height: 390 };
    const plan = { left: 500, top: 60, width: 340, height: 230 };
    const band = { left: 93, top: 286, width: 658, height: 104 };
    const left = placeBubble({ left: 609, top: 350, width: 100, height: 28 }, size, phoneView, [plan, band]);
    expect([plan, band].some((o) => overlaps({ ...left, ...size }, o))).toBe(false);
    // a phone: never wider than the screen
    const phone = placeBubble({ left: 200, top: 350, width: 90, height: 28 }, size, { width: 300, height: 390 }, []);
    expect(phone.left).toBe(12);
  });
});
