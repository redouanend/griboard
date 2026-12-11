// A1: a click on an element of the board (its menu with our wordings, from the keyboard too),
// quick answers under the tutor's questions, the three sends of the raised hand, and the two
// modes « Je participe » / « J'écoute » without the « Pas à pas » button. The API of the lesson
// « au fil » is simulated in the browser (fil-fake.ts): no model called, nothing paid.
// Run alone: `npx playwright test e2e/a1-clic.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Ev, type FakeDecision } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const bar = (page: Page) => page.getByTestId("answer-bar");

test.use({ viewport: { width: 1280, height: 720 } });

async function open(page: Page, fake: { decision?: FakeDecision; hand?: string; extra?: Ev; holdAfter?: string } = {}, speed = 10) {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, ...fake });
  await page.goto(`/lecon/nouvelle?enonce=x&vitesse=${speed}`);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
}

/** The statement written at the top of the notebook, in view, the lesson paused. */
async function statementInView(page: Page) {
  const text = page.locator(".lesson-frame [data-content='t_enonce']");
  await expect(text).toBeVisible({ timeout: 30_000 });
  await page.locator('[data-action="play"]').click(); // paused
  await page.waitForTimeout(1600);
  const f = (await frame(page).boundingBox())!;
  await page.mouse.move(f.x + f.width / 2, f.y + f.height * 0.25);
  await page.mouse.wheel(0, -3000);
  await expect.poll(async () => (await text.boundingBox())!.y).toBeGreaterThan(f.y + 60);
  return text;
}

test("two modes with our names, no « Pas à pas » button; the setting stays", async ({ page }) => {
  await open(page);
  const modes = page.locator(".chrome-pill.top-right .fil-mode button");
  await expect(modes).toHaveText(["Je participe", "J'écoute"]);
  await expect(page.locator('[data-action="step-mode"]')).toHaveCount(0);
  await expect(page.locator(".chrome-pill.top-right")).not.toContainText("Pas à pas");
});

test("a click on an element: circled in dots, its menu; Escape closes it; « Montre un exemple » sends it as the target", async ({ page }) => {
  await open(page, { holdAfter: "q1" });
  const text = await statementInView(page);
  const b = (await text.boundingBox())!;
  // hover: a light frame, no menu
  await page.mouse.move(b.x + b.width / 3, b.y + b.height / 2);
  await expect(page.locator("[data-block-frame='t_enonce']")).toHaveCount(1);
  await expect(page.locator("[data-block-action]")).toHaveCount(0);
  // click: circled in dots, the menu with our wordings
  await page.mouse.click(b.x + b.width / 3, b.y + b.height / 2);
  await expect(page.locator("[data-block-frame='t_enonce'][data-selected='1']")).toHaveCount(1);
  const menu = page.locator("[data-block-bar='t_enonce'] [data-block-action]");
  await expect(menu).toHaveText(["Explique-moi ça", "Encore plus simple", "Montre un exemple"]);
  await page.screenshot({ path: "e2e/captures/a1-menu-clic.png" });
  await page.keyboard.press("Escape");
  await expect(page.locator("[data-block-action]")).toHaveCount(0);
  await expect(frame(page)).toHaveAttribute("data-status", /paused|ended|beat-end/); // Escape did nothing else
  // again, then « Montre un exemple »: an intervention with the element as its target
  await page.mouse.click(b.x + b.width / 3, b.y + b.height / 2);
  await page.locator("[data-block-bar='t_enonce'] [data-block-action='exemple']").click();
  await expect.poll(async () => (await calls(page)).find((c) => c.kind === "bloc")).toMatchObject({ block: "t_enonce", action: "exemple" });
  const sent = (await calls(page)).find((c) => c.kind === "bloc") as unknown as { cible: { id: string; texte: string } };
  expect(sent.cible.id).toBe("t_enonce");
  expect(sent.cible.texte.length).toBeGreaterThan(5);
  await expect(frame(page)).toHaveAttribute("data-step", "q1", { timeout: 60_000 });
});

test("the keyboard: Tab to an element, Enter opens its menu, Escape closes it", async ({ page }) => {
  await open(page);
  await statementInView(page);
  const key = page.locator("[data-block-key='t_enonce']");
  await key.focus();
  await page.keyboard.press("Enter");
  await expect(page.locator("[data-block-bar='t_enonce'] [data-block-action='expliquer']")).toBeFocused();
  await page.keyboard.press("Escape");
  await expect(page.locator("[data-block-action]")).toHaveCount(0);
  await expect(key).toBeFocused();
  await page.keyboard.press(" ");
  await expect(page.locator("[data-block-bar='t_enonce'] [data-block-action]")).toHaveCount(3);
});

test("quick answers under the question of the step: its choices and « Je ne sais pas »; a click answers", async ({ page }) => {
  await open(page);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  const quick = bar(page).getByTestId("quick-answers");
  await expect(quick).toBeVisible();
  const choices = quick.locator("[data-quick='choix']");
  expect(await choices.count()).toBeGreaterThan(1);
  await expect(quick.locator("[data-quick='ne-sais-pas']")).toHaveText("Je ne sais pas");
  await page.screenshot({ path: "e2e/captures/a1-reponses-rapides.png" });
  await choices.nth(1).click();
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite" && c.after === "s3").pop()?.events?.some((e) => e.kind === "reponse"), { timeout: 60_000 }).toBe(true);
});

test("a question of the tutor: its two proposals and « Je ne sais pas »; a click is a typed answer", async ({ page }) => {
  await open(page, {
    decision: { reprise: "attendre" },
    hand: "C'est la dérivée du volume. Tu vois pourquoi ?",
    extra: { reponses_rapides: ["Oui, je vois", "Pas vraiment"] },
  });
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 }); // past the opening
  await page.waitForTimeout(400);
  await page.keyboard.press("c");
  await bar(page).getByLabel("Ta question").fill("pourquoi le cône ?");
  await bar(page).getByRole("button", { name: "Envoyer" }).click();
  const quick = bar(page).getByTestId("quick-answers");
  await expect(quick.locator("button")).toHaveText(["Oui, je vois", "Pas vraiment", "Je ne sais pas"], { timeout: 20_000 });
  await quick.getByRole("button", { name: "Pas vraiment" }).click();
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").map((c) => c.text)).toEqual(["pourquoi le cône ?", "Pas vraiment"]);
});

test("the raised hand: a click proposes three sends; one goes at once as an intervention", async ({ page }) => {
  await open(page, { hand: "Je reprends autrement." }, 1); // 1×: the step does not end meanwhile
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await page.keyboard.press("h");
  const hand = page.locator('[data-action="hand"]');
  await expect(hand).toHaveAttribute("data-up", "1");
  await hand.click();
  const menu = page.getByTestId("hand-menu");
  await expect(menu.locator("[data-hand-send]")).toHaveText(["J'ai pas compris", "Va plus loin", "Un exemple ?", "Baisser la main"]);
  await page.screenshot({ path: "e2e/captures/a1-main-levee.png" });
  await menu.getByRole("menuitem", { name: "Va plus loin" }).click();
  await expect(hand).toHaveAttribute("data-up", "0");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").map((c) => c.text)).toEqual(["Va plus loin"]);
});
