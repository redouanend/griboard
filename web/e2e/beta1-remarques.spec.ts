import { expect, test, type Locator, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir } from "./fil-fake";
import { openMore } from "./more";

// BETA1: « Remarque », noted during the lesson without hiding the board. The bubble opens (a
// click or R), the lesson goes on while the student writes (a beat passes), Enter sends
// (Shift+Enter: a new line), « ✓ Noté » for 1.5 s, a click elsewhere keeps the draft, Escape
// drops it; the remark reaches /admin with its context; the bubble covers neither what is
// written on the board nor the subtitle (1440×900, a phone in landscape 844×390, and 390×844
// where the lesson asks to turn the phone). « Signaler un problème » stays in the menu.
// Simulated API (SQLite, fake fil, fake voice): no call, no e-mail.

const SHOTS = "../docs/recette/beta1";

type Box = { x: number; y: number; width: number; height: number };
const meets = (a: Box, b: Box) => a.x < b.x + b.width && b.x < a.x + a.width && a.y < b.y + b.height && b.y < a.y + a.height;

/** What the bubble must never cover: what is written on the board and the subtitle. */
async function covered(page: Page, bubble: Locator): Promise<string[]> {
  const box = await bubble.boundingBox();
  expect(box).not.toBeNull();
  const view = page.viewportSize()!;
  expect(box!.x).toBeGreaterThanOrEqual(0);
  expect(box!.x + box!.width).toBeLessThanOrEqual(view.width);
  expect(box!.y).toBeGreaterThanOrEqual(0);
  const others = await page.evaluate(() => {
    const out: { what: string; x: number; y: number; width: number; height: number }[] = [];
    const add = (what: string, el: Element) => {
      const r = el.getBoundingClientRect();
      if (r.width > 0 && r.height > 0) out.push({ what, x: r.left, y: r.top, width: r.width, height: r.height });
    };
    document.querySelectorAll(".lesson-frame [data-el]").forEach((el) => add(`tableau ${el.getAttribute("data-el")}`, el));
    document.querySelectorAll(".subtitle .pill, .gribou-subtitle").forEach((el) => add("sous-titres", el));
    document.querySelectorAll(".chrome-pill[data-cover], .rotate > *").forEach((el) => add(el.className, el));
    return out;
  });
  return others.filter((o) => meets(box!, o)).map((o) => o.what);
}

async function start(page: Page, query = "") {
  await signIn(page);
  await fakeFil(page, { raw: await reservoir(page), id: `beta1${Date.now()}` });
  await page.goto(`/lecon/nouvelle?enonce=x${query}`);
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(page.locator('[data-action="remark"]')).toBeVisible({ timeout: 30_000 });
}

test.describe.configure({ mode: "serial" });

test("BETA1: the bubble opens, the lesson goes on, the remark is sent, with its context", async ({ page, context }) => {
  await page.setViewportSize({ width: 1440, height: 900 });
  await context.clearCookies();
  await start(page);
  const frame = page.locator(".lesson-frame");
  const button = page.locator('[data-action="remark"]');
  await expect(button).toContainText("Remarque");
  await expect(frame).toHaveAttribute("data-status", "playing", { timeout: 30_000 });
  await page.waitForTimeout(2500); // the board has started writing
  await page.screenshot({ path: `${SHOTS}/beta1-1440-ferme.png` });

  // R (no field focused): the bubble opens, the focus inside
  await page.locator("body").focus();
  await page.keyboard.press("r");
  const bubble = page.getByTestId("remark-bubble");
  const field = bubble.locator('[data-field="remark-text"]');
  await expect(bubble).toBeVisible();
  await expect(field).toBeFocused();
  await expect(field).toHaveValue(""); // the R itself is not typed
  expect(await covered(page, bubble)).toEqual([]);

  // the lesson goes on while the student writes: a beat passes, no pause; the shortcuts
  // (S subtitles, H hand, Space) are letters of the remark
  const seg = await frame.getAttribute("data-seg");
  await field.pressSequentially("Les schemas hors cadre ", { delay: 30 });
  await page.keyboard.press("Shift+Enter");
  await field.pressSequentially("et la voix va vite.", { delay: 30 });
  await expect(field).toHaveValue("Les schemas hors cadre \net la voix va vite.");
  await expect.poll(async () => frame.getAttribute("data-seg"), { timeout: 45_000 }).not.toBe(seg);
  await expect(frame).toHaveAttribute("data-status", "playing");
  await expect(page.locator('[data-action="hand"]')).toHaveAttribute("data-up", "0");
  await expect(page.locator(".lesson-bar, [data-testid='answer-bar']")).toHaveCount(0);
  expect(await covered(page, bubble)).toEqual([]);
  await page.screenshot({ path: `${SHOTS}/beta1-1440-bulle.png` });

  // Enter sends: closed, « ✓ Noté » for 1.5 s
  await page.keyboard.press("Enter");
  await expect(bubble).toHaveCount(0);
  const noted = page.getByTestId("remark-noted");
  await expect(noted).toHaveText("✓ Noté");
  await page.screenshot({ path: `${SHOTS}/beta1-1440-note.png` });
  await expect(noted).toHaveCount(0, { timeout: 4000 });

  // a click elsewhere closes and keeps the draft; Escape closes and drops it
  await button.click();
  await expect(field).toBeFocused();
  await field.fill("Un brouillon");
  await page.locator(".lesson-title").click();
  await expect(bubble).toHaveCount(0);
  await button.click();
  await expect(field).toHaveValue("Un brouillon");
  await page.keyboard.press("Escape");
  await expect(bubble).toHaveCount(0);
  await expect(frame).toHaveAttribute("data-status", "playing"); // Escape did nothing else
  await button.click();
  await expect(field).toHaveValue("");
  await field.fill("Deuxième remarque");
  await page.keyboard.press("Enter");
  await expect(page.getByTestId("remark-noted")).toBeVisible();

  // « Signaler un problème » is still in the menu
  await openMore(page);
  await expect(page.locator('[data-action="more-report"]')).toBeVisible();
  await page.keyboard.press("Escape");

  // /admin: the remarks, the most recent first, with their context
  await context.clearCookies();
  await signIn(page, "admin-e2e@exemple.fr");
  const listed = (await (await page.request.get("/api/admin/remarques")).json()) as { remarques: Record<string, unknown>[] };
  const mine = listed.remarques.filter((r) => String(r.lecon).startsWith("beta1"));
  expect(mine.map((r) => r.texte).slice(0, 2)).toEqual(["Deuxième remarque", "Les schemas hors cadre \net la voix va vite."]);
  const first = mine[1];
  expect(first.etape).toBeTruthy();
  expect(Number(first.moment)).toBeGreaterThan(0);
  expect(first.navigateur).toMatch(/^Chrome \d+/);
  expect(first.ecran).toBe("1440x900");
  expect(String(first.mode)).toContain("interactif");
  await page.goto("/admin");
  const section = page.getByTestId("admin-remarks");
  await expect(section).toContainText("Remarques de la bêta");
  await expect(section).toContainText("Deuxième remarque");
  await section.scrollIntoViewIfNeeded();
  await section.screenshot({ path: `${SHOTS}/beta1-admin.png` });
});

test("BETA1: on a phone, the bubble covers neither the board nor the subtitle", async ({ page, context }) => {
  // in landscape, where the lesson plays
  await page.setViewportSize({ width: 844, height: 390 });
  await context.clearCookies();
  await start(page);
  await expect(page.locator(".lesson-frame")).toHaveAttribute("data-status", "playing", { timeout: 30_000 });
  await page.waitForTimeout(2500);
  await page.locator('[data-action="remark"]').click();
  const bubble = page.getByTestId("remark-bubble");
  await expect(bubble.locator('[data-field="remark-text"]')).toBeFocused();
  expect(await covered(page, bubble)).toEqual([]);
  await page.screenshot({ path: `${SHOTS}/beta1-844x390-bulle.png` });
  await page.keyboard.press("Escape");

  // 390×844: MOB1, the lesson plays upright (no « Tourne ton téléphone »); the button stays in
  // the band of the controls, the bubble covers nothing
  await page.setViewportSize({ width: 390, height: 844 });
  await expect(page.locator(".lesson")).toHaveAttribute("data-portrait", "1");
  await expect(page.getByRole("alertdialog", { name: "Tourne ton téléphone" })).toHaveCount(0);
  await page.locator('[data-action="remark"]').click();
  await expect(bubble).toBeVisible();
  expect(await covered(page, bubble)).toEqual([]);
  await page.screenshot({ path: `${SHOTS}/beta1-390x844-bulle.png` });
  await bubble.locator('[data-field="remark-text"]').fill("Sur téléphone");
  await page.keyboard.press("Enter");
  await expect(page.getByTestId("remark-noted")).toBeVisible();
});
