// B1: « Télécharger » the board (the lesson's menu and the end of the lesson): a PNG and a PDF
// made in the browser, not empty, named after the lesson's title; « Imprimée » in the settings
// redoes the layout with Lexend (`/scenario/preparer?police=Lexend`). The lesson is simulated in
// the browser (fil-fake.ts): no call to any model.
import { readFileSync } from "node:fs";

import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";

test.use({ viewport: { width: 1280, height: 800 } });

async function open(page: Page) {
  await page.route("**/api/fin/**", (route) => route.fulfill({ json: { note: null, recap: false } }));
  await fakeFil(page, { raw: await reservoir(page) });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
}

async function download(page: Page, format: "png" | "pdf-zones" | "pdf-une") {
  const dialog = page.getByTestId("download-dialog");
  await expect(dialog).toBeVisible();
  await dialog.locator(`input[data-format="${format}"]`).check();
  const [file] = await Promise.all([
    page.waitForEvent("download", { timeout: 60_000 }),
    dialog.locator('[data-action="download-go"]').click(),
  ]);
  await expect(dialog.getByTestId("export-done")).toBeVisible({ timeout: 30_000 });
  const bytes = readFileSync((await file.path())!);
  return { name: file.suggestedFilename(), bytes };
}

test("the board as a PNG and a PDF, from the menu and from the end of the lesson", async ({ page }) => {
  await open(page);
  await page.waitForTimeout(1500); // a little of the board is written
  await page.locator('[data-action="more"]').click();
  await page.getByTestId("more-download").click();
  const png = await download(page, "png");
  expect(png.name).toMatch(/^[A-Za-z0-9 -]+\.png$/);
  expect([...png.bytes.subarray(1, 4)].map((c) => String.fromCharCode(c)).join("")).toBe("PNG");
  expect(png.bytes.length).toBeGreaterThan(5000);
  // the PNG is the whole board (1600 wide at least, its height from the notebook)
  const width = png.bytes.readUInt32BE(16);
  const height = png.bytes.readUInt32BE(20);
  expect(width).toBeGreaterThanOrEqual(1600);
  expect(height).toBeGreaterThan(500);
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("download-dialog")).toHaveCount(0);

  // the end of the lesson: « Télécharger » among the big buttons, a PDF of A4 pages
  await page.locator('[data-action="end-lesson"]').click();
  await page.getByTestId("finish-confirm").locator('[data-action="end-lesson-confirm"]').click();
  await expect(page.getByTestId("end-card")).toBeVisible({ timeout: 30_000 });
  await page.getByTestId("end-download").click();
  const pdf = await download(page, "pdf-zones");
  expect(pdf.name).toMatch(/^[A-Za-z0-9 -]+\.pdf$/);
  expect(pdf.name.replace(/\.pdf$/, "")).toBe(png.name.replace(/\.png$/, ""));
  const text = pdf.bytes.toString("latin1");
  expect(text.startsWith("%PDF-")).toBe(true);
  expect(text).toContain("/MediaBox [0 0 841.89 595.28]");
  expect(text).toContain("/DCTDecode");
  expect(pdf.bytes.length).toBeGreaterThan(5000);
  const one = await download(page, "pdf-une");
  expect(one.bytes.toString("latin1").match(/\/Type \/Page /g)).toHaveLength(1);
});

test("« Imprimée » lays the board out again with Lexend, without asking the model", async ({ page }) => {
  await open(page);
  const prepared: string[] = [];
  page.on("request", (r) => {
    if (r.url().includes("/scenario/preparer")) prepared.push(r.url());
  });
  await page.locator('[data-action="more"]').click();
  await page.locator('#lesson-more button[aria-label="Réglages"]').click();
  await page.locator('input[data-writing="imprimee"]').check();
  await expect.poll(() => prepared.some((u) => u.includes("police=Lexend")), { timeout: 20_000 }).toBe(true);
  await expect(page.locator('.lesson-frame svg.board text[font-family*="Lexend"]').first()).toBeAttached({ timeout: 20_000 });
  await expect(page.locator('.lesson-frame svg.board text[font-family*="Caveat"]')).toHaveCount(0, { timeout: 20_000 });
  const kept = await page.evaluate(() => JSON.parse(localStorage.getItem("griboard.reglages") ?? "{}"));
  expect(kept.font).toBe("Lexend");
  await page.locator('input[data-writing="manuscrite"]').check();
  await expect.poll(() => page.evaluate(() => JSON.parse(localStorage.getItem("griboard.reglages") ?? "{}").font)).toBe("Caveat");
});
