import { expect, test } from "@playwright/test";

import { fakeFil, reservoir } from "./fil-fake";

// B0a: the account « au dernier moment ». A lesson starts without an account; past 10 minutes of
// lesson (simulated: the time already counted is put in the browser) it pauses and asks an
// account; « Continuer avec Google » (simulated by the API: no call to Google) comes back to the
// lesson signed in; the board made without an account is on the server (« Mes tableaux » still
// shows it once the browser's copy is gone). Simulated API with a SQLite file, fake fil.
const TIME_KEY = "griboard.temps-sans-compte";
const BOARDS_KEY = "griboard.tableaux";
const STATEMENT = "Un réservoir conique se remplit à 2 m³/min.";

test("B0a: lesson without account → account asked at 10 min → Google (simulated) → board found", async ({ page, context }) => {
  await context.clearCookies();
  await page.addInitScript(([key]) => {
    if (window.localStorage.getItem(key) === null) window.localStorage.setItem(key, String(10 * 60_000 - 1500));
  }, [TIME_KEY] as const);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, state: 2 });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent(STATEMENT) + "&mode=exercise&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  // nobody signed in: the board is kept in this browser
  await expect.poll(() => page.evaluate((k) => window.localStorage.getItem(k) ?? "", BOARDS_KEY)).toContain('"t1"');
  const play = page.getByRole("button", { name: "Lecture", exact: true });
  if (await play.isVisible().catch(() => false)) await play.click();
  // 10 minutes reached: the lesson pauses, the window asks an account
  const dialog = page.getByTestId("account-dialog");
  await expect(dialog).toBeVisible({ timeout: 30_000 });
  await expect(dialog).toHaveAttribute("data-reason", "temps");
  await expect(dialog.getByRole("heading")).toHaveText("Crée ton compte pour continuer la leçon");
  await expect(page.getByRole("button", { name: "Pause", exact: true })).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/b0a-compte.png" });
  // the age first (15 and more)
  await dialog.locator('[data-field="age"]').fill("14");
  await dialog.locator('[data-action="account-google"]').click();
  await expect(dialog.getByTestId("account-note")).toContainText("15 ans et plus");
  await dialog.locator('[data-field="age"]').fill("17");
  await dialog.locator('[data-action="account-google"]').click();
  // back in the lesson, signed in: no window any more
  await page.waitForURL(/\/lecon\/nouvelle\?.*session=t1.*compte=ok/, { timeout: 30_000 });
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  const cookies = await context.cookies();
  const session = cookies.find((c) => c.name === "gb_session");
  expect(session?.httpOnly).toBe(true);
  expect(session?.sameSite).toBe("Lax");
  expect(cookies.find((c) => c.name === "gb_csrf")?.httpOnly).toBe(false);
  await page.waitForTimeout(1500);
  await expect(dialog).toHaveCount(0);
  // « Mes tableaux »: the board, from the server (the browser's copy erased)
  await page.goto("/tableaux");
  await expect(page.getByTestId("keep-boards")).toHaveAttribute("data-connecte", "1");
  await expect(page.locator('.boards-card[data-board="t1"]')).toContainText(raw.header.title);
  await page.evaluate((k) => window.localStorage.removeItem(k), BOARDS_KEY);
  await page.reload();
  await expect(page.locator('.boards-card[data-board="t1"]')).toContainText(raw.header.title);
  const listed = await page.evaluate(async () => (await (await fetch("/api/tableaux")).json()) as { boards: { id: string }[] });
  expect(listed.boards.map((b) => b.id)).toContain("t1");
});

test("B0a: without an account, « Mes tableaux » and paying ask one", async ({ page, context }) => {
  await context.clearCookies();
  await page.goto("/tableaux");
  await expect(page.getByTestId("keep-boards")).toContainText("dans ce navigateur seulement");
  await page.locator('[data-action="keep-boards"]').click();
  await expect(page.getByTestId("account-dialog")).toHaveAttribute("data-reason", "tableaux");
  await page.keyboard.press("Escape");
  await expect(page.getByTestId("account-dialog")).toHaveCount(0);
  await page.goto("/");
  await page.locator('[data-action="major-open"]').first().click();
  await page.getByTestId("major-dialog").locator('[data-offer="mensuel"] button').click();
  await expect(page.getByTestId("account-dialog")).toHaveAttribute("data-reason", "payer");
});
