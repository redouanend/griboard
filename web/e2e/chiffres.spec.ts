// Digit "1" distinct from "l" in every board font (Shadows and Kalam draw their digits with
// Handlee / Patrick Hand, fonts.css). Capture (ignored by git): e2e/captures/chiffres.png.
import { expect, test } from "@playwright/test";

const FAMILIES = ["Griboard Shadows", "Griboard Kalam", "Griboard Caveat", "Griboard Lexend"];
const LINES = ["125 − 10p = 15p", "l = 1"];

test("the digit 1 has its own glyph, wider than the letter l, in each font", async ({ page }) => {
  await page.goto("/dev/lecteur");
  await page.evaluate(async (families) => {
    await Promise.all(families.map((f) => document.fonts.load(`32px "${f}"`, "Aa 0123456789")));
  }, FAMILIES);
  const ems = await page.evaluate((families) => {
    const ctx = document.createElement("canvas").getContext("2d")!;
    return families.map((f) => {
      ctx.font = `100px "${f}"`;
      return { f, one: ctx.measureText("1").width / 100, ell: ctx.measureText("l").width / 100 };
    });
  }, FAMILIES);
  console.log("  advance of 1 / l (em):", ems.map((e) => `${e.f} ${e.one.toFixed(3)} / ${e.ell.toFixed(3)}`).join(" | "));
  const by = Object.fromEntries(ems.map((e) => [e.f, e]));
  expect(by["Griboard Shadows"].one).toBeCloseTo(0.338 * 0.9, 2); // Handlee at 90 %
  expect(by["Griboard Kalam"].one).toBeCloseTo(0.363, 2); // Patrick Hand
  for (const e of ems) expect(e.one).toBeGreaterThan(e.ell); // the 1 has a nose, l does not

  await page.evaluate(({ families, lines }) => {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 1200 420");
    svg.setAttribute("style", "position:fixed;inset:0;width:1200px;height:420px;background:#FBF8F1;z-index:99");
    svg.id = "chiffres";
    families.forEach((f, i) => {
      const t = document.createElementNS(ns, "text");
      t.setAttribute("x", "20");
      t.setAttribute("y", String(80 + i * 95));
      t.setAttribute("font-family", `"${f}"`);
      t.setAttribute("font-size", "44");
      t.setAttribute("fill", "#27323A");
      t.textContent = `${lines.join("    ")}    (${f.replace("Griboard ", "")})`;
      svg.appendChild(t);
    });
    document.body.appendChild(svg);
  }, { families: FAMILIES, lines: LINES });
  await page.setViewportSize({ width: 1200, height: 420 });
  await page.locator("#chiffres").screenshot({ path: "e2e/captures/chiffres.png" });
});
