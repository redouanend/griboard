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

type R = { x: number; y: number; width: number; height: number };
const meets = (a: R, b: R) =>
  Math.min(a.x + a.width, b.x + b.width) - Math.max(a.x, b.x) > 1 && Math.min(a.y + a.height, b.y + b.height) - Math.max(a.y, b.y) > 1;

/** R23: the element clicked seen whole, under no control; its menu over no element written. */
async function expectMenuClear(page: Page, id: string) {
  const vp = page.viewportSize()!;
  const el = (await page.locator(`.lesson-frame [data-content='${id}']`).boundingBox())!;
  expect(el.y).toBeGreaterThanOrEqual(0);
  expect(el.y + el.height).toBeLessThanOrEqual(vp.height);
  const covers = await page.locator(".chrome-pill, .zoom-ctl, .follow-btn, .answer-bar").evaluateAll((els) =>
    els.filter((e) => !e.closest("[hidden]")).map((e) => e.getBoundingClientRect()).filter((r) => r.width > 0).map((r) => ({ x: r.x, y: r.y, width: r.width, height: r.height })));
  expect(covers.length).toBeGreaterThan(2);
  for (const c of covers) expect(meets(el, c), `the element under a control ${JSON.stringify(c)}`).toBe(false);
  const items = await page.locator(`[data-block-bar='${id}'] [data-block-action]`).evaluateAll((els) =>
    els.map((e) => e.getBoundingClientRect()).map((r) => ({ x: r.x, y: r.y, width: r.width, height: r.height })));
  const keys = await page.locator("[data-block-key]").evaluateAll((els) =>
    els.map((e) => ({ id: e.getAttribute("data-block-key"), r: e.getBoundingClientRect() })).map(({ id, r }) => ({ id, x: r.x, y: r.y, width: r.width, height: r.height })));
  expect(keys.length).toBeGreaterThan(1);
  for (const item of items) {
    expect(meets(item, el), "the menu over the element clicked").toBe(false);
    for (const k of keys) if (k.id !== id) expect(meets(item, k), `the menu over ${k.id}`).toBe(false);
    for (const c of covers) expect(meets(item, c), "the menu under a control").toBe(false);
  }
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
  await page.waitForTimeout(900); // the view may move so that the element is seen whole
  await expectMenuClear(page, "t_enonce");
  await page.screenshot({ path: "e2e/captures/a1-menu-clic.png" });
  await page.screenshot({ path: "e2e/captures/r23-1-menu-apres.png" });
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

test("R23: on a board in four zones, step 1 goes on right under the title (no blank under the programme)", async ({ page }) => {
  const raw = await reservoir(page);
  (raw.header as Record<string, unknown>).quatre_zones = true; // a new lesson (T4)
  await fakeFil(page, { raw, holdAfter: "q1" });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(page.locator(".lesson-frame [data-content='t_enonce']")).toBeVisible({ timeout: 30_000 });
  await page.locator('[data-action="play"]').click(); // paused
  await page.waitForTimeout(1600);
  const f = (await frame(page).boundingBox())!;
  await page.mouse.move(f.x + f.width / 2, f.y + f.height * 0.25);
  await page.mouse.wheel(0, -3000); // the top of the board: its title and step 1
  await page.waitForTimeout(800);
  const key = (id: string) => page.locator(`[data-block-key='${id}']`).boundingBox();
  const title = (await key("g_titre"))!;
  const section = (await key("section:s1:0"))!;
  const statement = (await key("t_enonce"))!;
  await page.screenshot({ path: "e2e/captures/r23-4-debut-apres.png" });
  const k = (await frame(page).boundingBox())!.width / 1600; // screen px per notebook px, about
  expect(section.y - (title.y + title.height), "blank under the title").toBeLessThan(80 * Math.max(k, 0.5) + 40);
  expect(statement.y).toBeGreaterThan(section.y);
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
  // R23: the « À toi » box and its choices whole, under no control nor Gribou's bubble
  // while the camera settles too (the bar opens): sampled every 100 ms for 2 s
  const seen: string[] = [];
  for (let i = 0; i < 20; i++) {
    const b = await page.locator(".lesson-frame [data-el='ask:s3'] > rect").first().boundingBox();
    const pill = page.getByTestId("gribou-subtitle").locator(".pill");
    const g = (await pill.isVisible().catch(() => false)) ? await pill.boundingBox().catch(() => null) : null;
    if (b && g && meets(b, g)) seen.push(`${i * 100} ms: ${JSON.stringify(g)} over ${JSON.stringify(b)}`);
    await page.waitForTimeout(100);
  }
  expect(seen, "the bubble over the « À toi » box").toEqual([]);
  await expect(page.getByTestId("gribou-subtitle")).toBeVisible();
  const box = (await page.locator(".lesson-frame [data-el='ask:s3'] > rect").first().boundingBox())!;
  const bubble = (await page.getByTestId("gribou-subtitle").locator(".pill").boundingBox())!;
  const barBox = (await bar(page).boundingBox())!;
  expect(meets(bubble, box), "the bubble over the « À toi » box").toBe(false);
  expect(meets(bubble, barBox), "the bubble over the answer bar").toBe(false);
  const covers = await page.locator(".chrome-pill, .zoom-ctl, .follow-btn, .answer-bar, .subtitle .pill").evaluateAll((els) =>
    els.filter((e) => !e.closest("[hidden]")).map((e) => e.getBoundingClientRect()).filter((r) => r.width > 0).map((r) => ({ x: r.x, y: r.y, width: r.width, height: r.height })));
  for (const c of covers) expect(meets(box, c), `the « À toi » box under ${JSON.stringify(c)}`).toBe(false);
  for (const chip of await page.locator(".lesson-frame [data-choice]").all()) {
    const r = (await chip.locator("rect").boundingBox())!;
    const t = (await chip.locator("text").boundingBox())!;
    expect(r.x + r.width, "a choice past its box").toBeLessThanOrEqual(box.x + box.width + 1);
    expect(t.x + t.width, "a choice's text past its chip").toBeLessThanOrEqual(r.x + r.width + 1);
  }
  await page.screenshot({ path: "e2e/captures/a1-reponses-rapides.png" });
  await page.screenshot({ path: "e2e/captures/r23-2-choix-apres.png" });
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
