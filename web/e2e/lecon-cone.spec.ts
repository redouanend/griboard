// Lesson screen (S06) on /lecon/cone: computer (1280 x 720), phone in landscape (844 x 390)
// and upright ("Tourne ton téléphone"). Captures in e2e/captures/lecon-*.png (ignored by git).
import { expect, test, type Page } from "@playwright/test";

const frame = (page: Page) => page.locator(".lesson-frame");

async function open(page: Page, url = "/lecon/cone?vitesse=10") {
  await page.goto(url);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
}

/** Pause in the middle of the sentence of segment `i`. */
async function seekMidSentence(page: Page, i: number) {
  await page.evaluate((k) => {
    const p = (window as unknown as { __player: { segments: () => { start: number; dur: number }[]; seekTime: (t: number) => void } }).__player;
    const s = p.segments()[k];
    p.seekTime(s.start + s.dur * 0.45);
  }, i);
}

/** Play to the end, showing every solution (a choice is clicked first). */
async function playToEnd(page: Page) {
  for (let guard = 0; guard < 60; guard++) {
    await expect(frame(page)).toHaveAttribute("data-status", /ended|waiting/, { timeout: 120_000 });
    if ((await frame(page).getAttribute("data-status")) === "ended") return;
    const choice = page.locator("[data-choice]").first();
    if (await choice.count()) await choice.click();
    await page.locator('[data-action="solution"]').click();
  }
}

test.describe("computer", () => {
  test.use({ viewport: { width: 1280, height: 720 } });

  test("full page, karaoke subtitle, controls, shortcuts, answer bar, played to the end", async ({ page }) => {
    await open(page);
    // the board keeps 16:9 and fills the free height
    const box = (await frame(page).boundingBox())!;
    expect(Math.abs(box.width / box.height - 16 / 9)).toBeLessThan(0.01);
    expect(box.height).toBeGreaterThan(720 - 44 - 52 - 30);

    await page.locator('[data-action="start"]').click();
    await expect(frame(page)).toHaveAttribute("data-status", "playing");
    await seekMidSentence(page, 1);
    const sub = page.getByTestId("subtitle");
    await expect(sub).toBeVisible();
    const said = Number(await sub.getAttribute("data-said"));
    expect(said).toBeGreaterThan(0);
    expect(said).toBeLessThan(Number(await sub.getAttribute("data-words")));
    // one line on a computer, inside the band at the bottom of the board
    const pill = (await sub.locator(".pill").boundingBox())!;
    expect(pill.height).toBeLessThan(box.height * 0.08);
    expect(pill.y + pill.height).toBeLessThanOrEqual(box.y + box.height + 1);
    await expect(sub.locator(".w.said").first()).toBeVisible();
    await expect(page.getByTestId("answer-bar")).toBeVisible(); // the board stopped
    await frame(page).screenshot({ path: "e2e/captures/lecon-cone-karaoke.png" });
    await page.screenshot({ path: "e2e/captures/lecon-cone-ordinateur.png" });

    // shortcuts: S (subtitles), arrows (beats), space (play / pause)
    await page.mouse.click(5, 300); // the page margin, beside the board
    await page.keyboard.press("s");
    await expect(sub).toHaveCount(0);
    await page.keyboard.press("s");
    await expect(page.getByTestId("subtitle")).toBeVisible();
    await page.keyboard.press("ArrowRight");
    await expect(frame(page)).toHaveAttribute("data-seg", "2");
    await page.keyboard.press("ArrowLeft");
    await expect(frame(page)).toHaveAttribute("data-seg", "1");
    await page.keyboard.press(" ");
    await expect(frame(page)).toHaveAttribute("data-status", "playing");
    await expect(page.getByTestId("answer-bar")).toHaveCount(0); // hidden while the board plays
    await page.keyboard.press(" ");
    await expect(frame(page)).toHaveAttribute("data-status", "paused");

    // the coming soon buttons are there, disabled
    await expect(page.getByRole("button", { name: /Explique-moi autrement/ })).toBeDisabled();
    await expect(page.getByRole("button", { name: /J'ai une question/ })).toBeDisabled();

    // a question: free answer, expected answer shown, history
    await page.locator('[data-action="play"]').click();
    await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 60_000 });
    await page.getByLabel("Ta réponse").fill("plus lentement");
    await page.getByRole("button", { name: "Envoyer" }).click();
    await expect(page.getByTestId("answer-bar")).toContainText("Réponse attendue");
    await page.getByRole("button", { name: "Historique" }).click();
    await expect(page.locator(".history li.eleve")).toContainText("plus lentement");
    await page.screenshot({ path: "e2e/captures/lecon-cone-question.png" });
    await page.getByRole("button", { name: "Historique" }).click();
    await page.locator('[data-action="continue"]').click();

    // settings panel, step-by-step mode: the beat waits for "Suivant"
    await page.getByRole("button", { name: "Réglages" }).click();
    await page.getByLabel(/Pas à pas/).check();
    await page.getByRole("button", { name: "Réglages" }).click();
    await expect(frame(page)).toHaveAttribute("data-status", "beat-end", { timeout: 30_000 });
    const seg = Number(await frame(page).getAttribute("data-seg"));
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur()); // space on a focused button clicks it
    await page.keyboard.press(" ");
    await expect(frame(page)).toHaveAttribute("data-seg", String(seg + 1));
    await page.getByRole("button", { name: "Réglages" }).click();
    await page.getByLabel(/Pas à pas/).uncheck();
    await page.getByRole("button", { name: "Réglages" }).click();
    // the setting is kept in the browser
    const kept = await page.evaluate(() => JSON.parse(localStorage.getItem("griboard.reglages") ?? "{}"));
    expect(kept.stepMode).toBe(false);

    // "Passer" goes to the next step
    const step = await page.getByTestId("step-label").innerText();
    await page.locator('[data-action="skip"]').click();
    await expect(page.getByTestId("step-label")).not.toHaveText(step);

    if ((await frame(page).getAttribute("data-status")) !== "playing") await page.locator('[data-action="play"]').click();
    await playToEnd(page);
    await expect(frame(page)).toHaveAttribute("data-status", "ended");
  });

  test("dark theme from the device", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    await open(page);
    await expect(page.locator(".lesson")).toHaveAttribute("data-theme", "dark");
    await page.locator('[data-action="start"]').click();
    await seekMidSentence(page, 3);
    await expect(page.getByTestId("subtitle")).toBeVisible();
    await page.screenshot({ path: "e2e/captures/lecon-cone-sombre.png" });
  });
});

test.describe("phone in landscape", () => {
  test.use({ viewport: { width: 844, height: 390 }, hasTouch: true });

  test("icons only, bars hidden while the board plays and shown again on a touch", async ({ page }) => {
    await open(page, "/lecon/cone");
    const root = page.locator(".lesson");
    await expect(root).toHaveAttribute("data-compact", "1");
    await expect(page.locator(".rotate")).toHaveCount(0);
    const box = (await frame(page).boundingBox())!;
    expect(box.height).toBeGreaterThan(385); // the board takes the whole height
    await page.locator('[data-action="start"]').click();
    await seekMidSentence(page, 1);
    await page.locator('[data-action="play"]').click();
    await expect(root).toHaveAttribute("data-chrome", "hidden", { timeout: 6_000 });
    await expect(page.getByTestId("subtitle")).toBeVisible();
    const pill = (await page.getByTestId("subtitle").locator(".pill").boundingBox())!;
    expect(pill.height).toBeLessThan(box.height * 0.2); // two lines at most
    await page.screenshot({ path: "e2e/captures/lecon-cone-telephone.png" });
    await frame(page).tap({ position: { x: 400, y: 200 } });
    await expect(root).toHaveAttribute("data-chrome", "shown");
    await page.screenshot({ path: "e2e/captures/lecon-cone-telephone-barres.png" });
  });
});

test.describe("phone upright", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });

  test("asks to turn the phone, then goes away in landscape", async ({ page }) => {
    await open(page, "/lecon/cone");
    await expect(page.locator(".rotate")).toBeVisible();
    await expect(page.locator(".rotate")).toContainText("Tourne ton téléphone");
    await page.screenshot({ path: "e2e/captures/lecon-tourne-telephone.png" });
    await page.setViewportSize({ width: 844, height: 390 });
    await expect(page.locator(".rotate")).toHaveCount(0);
  });
});
