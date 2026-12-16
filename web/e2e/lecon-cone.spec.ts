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

async function setSpeed(page: Page, v: number) {
  await page.evaluate((x) => (window as unknown as { __player: { speed: (v: number) => void } }).__player.speed(x), v);
}

/** The open answer bar lies under the board (16:9, top, centred): nothing covers the drawing. */
async function expectBarUnderBoard(page: Page) {
  const bar = page.getByTestId("answer-bar");
  await expect(bar).toBeVisible();
  await expect.poll(async () => {
    const f = (await frame(page).boundingBox())!;
    const b = (await bar.boundingBox())!;
    return b.y - (f.y + f.height);
  }).toBeGreaterThanOrEqual(0);
  const f = (await frame(page).boundingBox())!;
  expect(Math.abs(f.width / f.height - 16 / 9)).toBeLessThan(0.01);
  const stage = (await page.locator(".lesson-stage").boundingBox())!;
  expect(Math.abs(f.y - stage.y)).toBeLessThan(2); // aligned at the top
  expect(Math.abs(f.x + f.width / 2 - (stage.x + stage.width / 2))).toBeLessThan(2); // centred
  // the bottom of the drawing (just above the subtitle band) is not covered by anything
  const y = f.y + f.height * (820 / 900);
  for (const x of [0.1, 0.5, 0.9].map((k) => f.x + f.width * k)) {
    const inBoard = await page.evaluate(([px, py]) => !!document.elementFromPoint(px, py)?.closest(".lesson-frame svg.board"), [x, y]);
    expect(inBoard).toBe(true);
  }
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

    await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
    await expect(frame(page)).toHaveAttribute("data-status", "playing");
    await seekMidSentence(page, 1);
    await setSpeed(page, 0.5);
    await page.locator('[data-action="play"]').click();
    const sub = page.getByTestId("subtitle");
    await expect(sub).toBeVisible();
    const said = Number(await sub.getAttribute("data-said"));
    expect(said).toBeGreaterThan(0);
    expect(said).toBeLessThan(Number(await sub.getAttribute("data-words")));
    // one line on a computer, inside the band reserved at the bottom of the board (828-900 of 900)
    const pill = (await sub.locator(".pill").boundingBox())!;
    expect(pill.height).toBeLessThan(box.height * 0.08);
    expect(pill.y).toBeGreaterThanOrEqual(box.y + box.height * (828 / 900) - 1);
    expect(pill.y + pill.height).toBeLessThanOrEqual(box.y + box.height + 1);
    await expect(sub.locator(".w.said").first()).toBeVisible();
    await frame(page).screenshot({ path: "e2e/captures/lecon-cone-karaoke.png" });

    // shortcuts: S (subtitles)
    await page.mouse.click(5, 300); // the page margin, beside the board
    await page.keyboard.press("s");
    await expect(sub).toHaveCount(0);
    await page.keyboard.press("s");
    await expect(page.getByTestId("subtitle")).toBeVisible();

    // a pause: no subtitle (the tutor does not speak), the bar opens under the board, which shrinks
    await page.keyboard.press(" ");
    await expect(frame(page)).toHaveAttribute("data-status", "paused");
    await expect(page.getByTestId("subtitle")).toHaveCount(0);
    await expectBarUnderBoard(page);
    await page.screenshot({ path: "e2e/captures/lecon-cone-ordinateur.png" });
    // closed: the board takes its full size again
    await page.locator('[data-action="close-bar"]').click();
    await expect(page.getByTestId("answer-bar")).toHaveCount(0);
    await expect.poll(async () => (await frame(page).boundingBox())!.height).toBeCloseTo(box.height, 0);

    // arrows (beats), space (play / pause)
    const at = Number(await frame(page).getAttribute("data-seg"));
    await page.keyboard.press("ArrowRight");
    await expect(frame(page)).toHaveAttribute("data-seg", String(at + 1));
    await page.keyboard.press("ArrowLeft");
    await expect(frame(page)).toHaveAttribute("data-seg", String(at));
    await setSpeed(page, 10);
    await page.keyboard.press(" ");
    await expect(frame(page)).toHaveAttribute("data-status", "playing");
    await expect(page.getByTestId("answer-bar")).toHaveCount(0); // hidden while the board plays
    await page.keyboard.press(" ");
    await expect(frame(page)).toHaveAttribute("data-status", "paused");
    await expect(page.getByTestId("answer-bar")).toBeVisible(); // open again at the next pause

    // the coming soon buttons are there, disabled
    await expect(page.getByRole("button", { name: /Explique-moi autrement/ })).toBeDisabled();
    await expect(page.getByRole("button", { name: /J'ai une question/ })).toBeDisabled();

    // a question: free answer, expected answer shown, history
    await page.locator('[data-action="play"]').click();
    await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 60_000 });
    await expectBarUnderBoard(page); // during a question too
    await page.getByLabel("Ta réponse").fill("plus lentement");
    await page.getByRole("button", { name: "Envoyer" }).click();
    await expect(page.getByTestId("answer-bar")).toContainText("Réponse attendue");
    await page.screenshot({ path: "e2e/captures/lecon-cone-question.png" });
    // S11e: no « Continuer » after an answer: the solution, then the lesson goes on by itself
    await expect(frame(page)).not.toHaveAttribute("data-status", "waiting", { timeout: 10_000 });
    await page.getByRole("button", { name: "Historique" }).click();
    await expect(page.locator(".history li.eleve")).toContainText("plus lentement");
    await page.getByRole("button", { name: "Historique" }).click();

    // settings panel, step-by-step mode (A1: « Chaque phrase attend « Suivant » »): the beat waits
    // for "Suivant"
    await page.getByRole("button", { name: "Réglages" }).click();
    await page.getByLabel(/Chaque phrase attend/).check();
    await page.getByRole("button", { name: "Réglages" }).click();
    await expect(frame(page)).toHaveAttribute("data-status", "beat-end", { timeout: 30_000 });
    const seg = Number(await frame(page).getAttribute("data-seg"));
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur()); // space on a focused button clicks it
    await page.keyboard.press(" ");
    await expect(frame(page)).toHaveAttribute("data-seg", String(seg + 1));
    await page.getByRole("button", { name: "Réglages" }).click();
    await page.getByLabel(/Chaque phrase attend/).uncheck();
    await page.getByRole("button", { name: "Réglages" }).click();
    // the setting is kept in the browser
    const kept = await page.evaluate(() => JSON.parse(localStorage.getItem("griboard.reglages") ?? "{}"));
    expect(kept.stepMode).toBe(false);

    // "Passer" goes to the next step
    // (S11h: at speed 10 the lesson may have reached a question: « Passer » first shows its box,
    // then its solution, then goes on: a few clicks at most)
    const step = await page.getByTestId("step-label").innerText();
    for (let k = 0; k < 3 && (await page.getByTestId("step-label").innerText()) === step; k++) {
      await page.locator('[data-action="skip"]').click();
      await page.waitForTimeout(300);
    }
    await expect(page.getByTestId("step-label")).not.toHaveText(step);

    if ((await frame(page).getAttribute("data-status")) !== "playing") await page.locator('[data-action="play"]').click();
    await playToEnd(page);
    await expect(frame(page)).toHaveAttribute("data-status", "ended");
  });

  test("a dark device: the lesson stays light (C3)", async ({ page }) => {
    await page.emulateMedia({ colorScheme: "dark" });
    await open(page);
    await expect(page.locator(".lesson")).toHaveAttribute("data-theme", "light");
    await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
    await seekMidSentence(page, 3);
    await setSpeed(page, 0.5);
    await page.locator('[data-action="play"]').click();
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
    await expect(page.locator(".lesson-frame[data-started]")).toBeVisible({ timeout: 60_000 }); // starts by itself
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
    // a pause: the bar sits under the board, above the controls
    await page.locator('[data-action="play"]').tap();
    await expect(frame(page)).toHaveAttribute("data-status", "paused");
    await expectBarUnderBoard(page);
    const bar = (await page.getByTestId("answer-bar").boundingBox())!;
    const controls = (await page.locator(".lesson-controls").boundingBox())!;
    expect(bar.y + bar.height).toBeLessThanOrEqual(controls.y + 1);
    await page.screenshot({ path: "e2e/captures/lecon-cone-telephone-pause.png" });
  });
});

test.describe("phone upright", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true });

  // MOB1: the lesson plays upright (no « Tourne ton téléphone »): the board on top, full width
  test("plays upright, the board on top; landscape still works", async ({ page }) => {
    await open(page, "/lecon/cone");
    await expect(page.locator(".rotate")).toHaveCount(0);
    await expect(page.locator(".lesson")).toHaveAttribute("data-portrait", "1");
    const frame = (await page.locator(".lesson-frame").boundingBox())!;
    expect(frame.width).toBeGreaterThan(380);
    expect(frame.y).toBeLessThan(120);
    await page.screenshot({ path: "e2e/captures/lecon-portrait.png" });
    await page.setViewportSize({ width: 844, height: 390 });
    await expect(page.locator(".lesson")).not.toHaveAttribute("data-portrait", "1");
  });
});
