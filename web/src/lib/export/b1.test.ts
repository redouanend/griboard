// B1: the file's name, the page cuts, the fonts embedded, the PDF written by hand; the writing
// of the board (« Manuscrite » / « Imprimée ») kept in the browser and read from the account.
import { describe, expect, it } from "vitest";

import { readMe } from "@/lib/compte/account";
import { DEFAULT_FONT } from "@/lib/board/fonts";
import { endButtons } from "@/lib/fin/fin";
import { DEFAULT_SETTINGS, HAND_FONTS, PRINTED_FONT, preparerUrl, sanitizeSettings, withWriting, writingOf } from "@/lib/lesson/settings";
import { writingChanges } from "@/lib/lesson/writing";

import {
  A4_H, A4_W, buildPdf, exportFileName, exportScale, FALLBACK_NAME, fontFaceCss, PDF_MAX, pageCuts, pdfPlacement, trimmedHeight, usedFamilies,
} from "./board-export";

describe("the file's name", () => {
  it("keeps letters, digits, spaces and hyphens", () => {
    expect(exportFileName("Équation du 2nd degré : Δ > 0 !", "png")).toBe("Equation du 2nd degre 0.png");
    expect(exportFileName("Le cône (volume) - exercice 3", "pdf-zones")).toBe("Le cone volume - exercice 3.pdf");
    expect(exportFileName("l'intégrale/primitive", "pdf-une")).toBe("l integrale primitive.pdf");
    expect(exportFileName("../../etc/passwd", "png")).toBe("etc passwd.png");
  });
  it("is never empty nor too long", () => {
    expect(exportFileName("", "png")).toBe(`${FALLBACK_NAME}.png`);
    expect(exportFileName("∫∑ ?!", "pdf-une")).toBe(`${FALLBACK_NAME}.pdf`);
    expect(exportFileName("a".repeat(300), "png")).toBe(`${"a".repeat(80)}.png`);
    for (const t of ["x<y>", "a\nb", "c\u0000d", "e*f|g"]) expect(exportFileName(t, "png")).toMatch(/^[A-Za-z0-9 -]+\.png$/);
  });
});

describe("the pages of the PDF", () => {
  const pageH = Math.round((1600 * A4_H) / A4_W); // 1131
  it("cuts a notebook into A4 landscape zones, covering it all", () => {
    const cuts = pageCuts(1600, 3000, []);
    expect(cuts[0]).toEqual([0, pageH]);
    expect(cuts.at(-1)![1]).toBe(3000);
    for (let i = 1; i < cuts.length; i++) expect(cuts[i][0]).toBe(cuts[i - 1][1]);
  });
  it("never cuts through a block when a gap is near", () => {
    const blocks: [number, number][] = [[0, 500], [520, 900], [920, 1300], [1320, 1500]];
    const cuts = pageCuts(1600, 1500, blocks);
    expect(cuts[0]).toEqual([0, 908]); // after the 2nd block (the 3rd crosses the page's end)
    for (const [, end] of cuts.slice(0, -1)) expect(blocks.some(([a, b]) => a < end && end < b)).toBe(false);
  });
  it("cuts a block taller than a page at the page's height", () => {
    expect(pageCuts(1600, 2500, [[0, 2500]])[0]).toEqual([0, pageH]);
  });
  it("a short board is one page", () => {
    expect(pageCuts(1600, 900, [[100, 400]])).toEqual([[0, 900]]);
  });
  it("places the image on A4, or makes one tall page", () => {
    const p = pdfPlacement({ w: 2400, h: 1200 }, false);
    expect([p.pw, p.ph]).toEqual([A4_W, A4_H]);
    expect(p.dw).toBeLessThanOrEqual(A4_W);
    expect(p.y + p.dh).toBeLessThanOrEqual(A4_H);
    const one = pdfPlacement({ w: 1600, h: 6000 }, true);
    expect(one.pw).toBe(A4_W);
    expect(one.ph).toBeCloseTo((A4_W * 6000) / 1600);
    expect(pdfPlacement({ w: 1600, h: 60000 }, true).ph).toBe(PDF_MAX);
  });
  it("stops under the last written element", () => {
    expect(trimmedHeight(5000, 1200)).toBe(1280);
    expect(trimmedHeight(5000, 100)).toBe(900);
    expect(trimmedHeight(1000, 4000)).toBe(1000);
    expect(trimmedHeight(3000, null)).toBe(3000);
  });
  it("draws a long notebook smaller (canvas limits)", () => {
    expect(exportScale(1600, 900)).toBe(1.5);
    expect(exportScale(1600, 40000) * 40000).toBeLessThanOrEqual(16000);
  });
});

describe("the PDF written by hand", () => {
  const jpeg = new Uint8Array([0xff, 0xd8, 0xff, 0xe0, 1, 2, 3, 0xff, 0xd9]);
  const pdf = buildPdf([{ jpeg, w: 10, h: 5 }, { jpeg, w: 10, h: 3 }], false, "Le cône");
  const text = new TextDecoder("latin1").decode(pdf);
  it("has a header, pages, images and an end", () => {
    expect(text.startsWith("%PDF-1.4")).toBe(true);
    expect(text.trimEnd().endsWith("%%EOF")).toBe(true);
    expect(text).toContain("/Count 2");
    expect(text.match(/\/Subtype \/Image/g)).toHaveLength(2);
    expect(text).toContain("/Filter /DCTDecode");
    expect(text).toContain("/Title (Le cne)"); // ASCII only in the info
  });
  it("its cross-reference table points at each object", () => {
    const start = Number(/startxref\n(\d+)/.exec(text)![1]);
    expect(text.slice(start, start + 4)).toBe("xref");
    const rows = text.slice(start).split("\n").slice(3, 3 + 9);
    rows.forEach((row, i) => {
      const at = Number(row.slice(0, 10));
      expect(text.slice(at, at + `${i + 1} 0 obj`.length)).toBe(`${i + 1} 0 obj`);
    });
  });
  it("the stream lengths are right", () => {
    const m = /\/Length (\d+) >>\nstream\n([^]*?)\nendstream/.exec(text)!;
    expect(m[2].length).toBe(Number(m[1]));
  });
});

describe("the fonts embedded", () => {
  it("only the families the board uses", () => {
    const svg = '<svg><text font-family="&quot;Griboard Caveat&quot;">a</text><text font-family="Griboard Kalam">1</text></svg>';
    expect(usedFamilies(svg)).toEqual(["Griboard Kalam", "Griboard Caveat"]);
    const css = fontFaceCss(["Griboard Kalam"], { "/fonts/Kalam-Regular.ttf": "data:font/ttf;base64,AA", "/fonts/PatrickHand-Digits.ttf": "data:x" });
    expect(css.match(/@font-face/g)).toHaveLength(2);
    expect(css).toContain("unicode-range: U+0030-0039");
    expect(css).not.toContain("/fonts/"); // never a link: the image has no network
  });
});

describe("the writing of the board", () => {
  it("« Imprimée » takes Lexend, « Manuscrite » the handwriting chosen before", () => {
    const kalam = { ...DEFAULT_SETTINGS, font: "Kalam", handFont: "Kalam" };
    expect(writingOf(kalam)).toBe("manuscrite");
    const printed = withWriting(kalam, "imprimee");
    expect(printed.font).toBe(PRINTED_FONT);
    expect(writingOf(printed)).toBe("imprimee");
    expect(withWriting(printed, "manuscrite").font).toBe("Kalam");
    expect(withWriting(kalam, "manuscrite")).toBe(kalam);
    expect(writingChanges(kalam, "imprimee")).toEqual({ font: "Lexend" });
    expect(writingChanges(printed, "manuscrite")).toEqual({ font: "Kalam" });
    expect(HAND_FONTS.map((f) => f.key)).not.toContain(PRINTED_FONT);
  });
  it("the layout is redone by /scenario/preparer with the font", () => {
    expect(preparerUrl(withWriting(DEFAULT_SETTINGS, "imprimee").font)).toBe("/api/scenario/preparer?police=Lexend");
  });
  it("is read back from the browser with care", () => {
    expect(writingOf(sanitizeSettings({ font: "Lexend", v: 2 }))).toBe("imprimee");
    expect(sanitizeSettings({ font: "Lexend", v: 2 }).handFont).toBe(DEFAULT_FONT.key);
    expect(sanitizeSettings({ font: "Kalam", v: 2 }).handFont).toBe("Kalam");
    expect(sanitizeSettings({ font: "Lexend", handFont: "Lexend", v: 2 }).handFont).toBe(DEFAULT_FONT.key);
    expect(sanitizeSettings({ font: "Lexend", handFont: "Comic", v: 2 }).handFont).toBe(DEFAULT_FONT.key);
  });
  it("is read from the account", () => {
    const eleve = { id: "s", email: "a@b.fr", nom: null, age: null };
    expect(readMe({ connecte: true, eleve: { ...eleve, ecriture: "imprimee" } }).eleve?.ecriture).toBe("imprimee");
    expect(readMe({ connecte: true, eleve: { ...eleve, ecriture: "gothique" } }).eleve?.ecriture).toBeUndefined();
    expect(readMe({ connecte: true, eleve: { ...eleve, ecriture: null } }).eleve).not.toHaveProperty("ecriture");
  });
  it("« Télécharger » on the end of the lesson", () => {
    expect(endButtons({ recap: true, share: false, download: true })).toEqual(["continuer", "recap", "revoir", "telecharger", "quitter"]);
  });
});
