// R25 (test of 11/12, « Recommence la vallée »): « recommence <élément> » typed is a direct order:
// the element named is written again in place, then the lesson goes back where it was, without
// the tutor's decision and never on a page « Ta question »; nothing named so on the board: the
// step being played again. An answer zone writes in its wide part and no text runs out of its
// card. A click of the menu (« Encore plus simple »): no « Petite pause » while it is prepared.
// Lesson « au fil » simulated (`fil-fake`), the layout by the local API: nothing paid.
// Run alone: `npx playwright test e2e/r25-recommence.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Fake } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const ZONE_X = 1600 + 160; // ANNEX_X0 (api/app/scenario/layout.py)

test.use({ viewport: { width: 1280, height: 720 } });

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill(text);
  await bar.getByRole("button", { name: "Envoyer" }).click();
}

async function open(page: Page, fake: Partial<Fake> = {}, speed = 4, zones = false) {
  const raw = await reservoir(page);
  if (zones) (raw.header as Record<string, unknown>).quatre_zones = true;
  await fakeFil(page, { raw, ...fake });
  await page.goto(`/lecon/nouvelle?enonce=x&vitesse=${speed}&deroule=expose`);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
}

const kinds = async (page: Page) => (await calls(page)).map((c) => c.kind);
/** Where an element is drawn on the board (its own coordinates). */
const bbox = (page: Page, id: string) =>
  page.evaluate((id) => {
    const el = document.querySelector(`.lesson-frame svg.board [data-el="${id}"] [data-content="${id}"]`) ?? document.querySelector(`.lesson-frame svg.board [data-el="${id}"]`) ?? document.querySelector(`.lesson-frame svg.board [data-note="${id}"]`);
    const b = (el as SVGGraphicsElement | null)?.getBBox();
    return b ? [b.x, b.y, b.width, b.height] : null;
  }, id);

test("R25: « Recommence le problème »: written again in place, then back, without the tutor", async ({ page }) => {
  await open(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await ask(page, "Recommence le problème");
  // the step that wrote it plays again (its section, its statement…), then the lesson comes back
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 15_000 });
  await page.waitForTimeout(400);
  await page.screenshot({ path: "e2e/captures/r25-recommence-element.png" });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  const k = await kinds(page);
  expect(k).not.toContain("intervention");
  expect(k).not.toContain("bloc");
  const told = (await calls(page)).filter((c) => c.kind === "ordre");
  expect(told).toHaveLength(1);
  expect(told[0].texte).toBe("Recommence le problème");
  await expect(frame(page)).not.toHaveAttribute("data-step", /^q\d/);
});

test("R25: « Recommence la vallée » with no vallée on the board: the step played again, no page « Ta question »", async ({ page }) => {
  await open(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await ask(page, "Recommence la vallée");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "ordre").length, { timeout: 10_000 }).toBe(1);
  await expect(page.getByTestId("hand-reply")).toHaveCount(0, { timeout: 15_000 });
  expect(await kinds(page)).not.toContain("intervention");
  await expect(frame(page)).toHaveAttribute("data-step", "s2");
  await expect(page.locator('.lesson-frame > svg.board g[data-annex]')).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/r25-recommence-etape.png" });
});

const LONG = "Ok, on reprend, je te réécris la vallée, et on regarde où la pente devient nulle.";
const MINI = [
  { do: "draw", el: { type: "text", id: "q1_t", text: "Recommencer la vallée", bold: true, zone: "aparte" } },
  { do: "draw", el: { type: "text", id: "q1_u", text: LONG, zone: "aparte" } },
  { do: "draw", el: { type: "note", id: "q1_n", title: "La vallée", lines: ["Une parabole en U. Son point le plus bas : la pente y vaut zéro."] } },
  { do: "draw", el: { type: "text", id: "q1_v", text: "La bille s'arrête là où la **pente est nulle**.", aside: true } },
];

test("R25: an answer zone writes in its wide part, no text runs out of its box", async ({ page }) => {
  await open(page, { forme: "tableau", cutForBoard: true, hand: "Je te le montre au tableau.", miniDo: MINI, voice: 2 }, 1, true);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await page.waitForTimeout(600);
  await ask(page, "montre-moi la vallée au tableau");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 60_000 });
  await expect(page.locator('[data-el="q1_v"]').first()).toBeVisible({ timeout: 60_000 });
  await page.waitForTimeout(700); // written (the zone is still in view)
  await page.screenshot({ path: "e2e/captures/r25-ta-question.png" });
  // the texts in the wide left part of the zone (not the narrow column on the right)
  for (const id of ["q1_t", "q1_u", "q1_v"]) {
    const b = await bbox(page, id);
    expect(b, id).not.toBeNull();
    expect(b![0], id).toBeLessThan(ZONE_X + 100);
    expect(b![0] + b![2], id).toBeLessThanOrEqual(ZONE_X + 24 + 624 + 2); // within `fil`
  }
  const note = await bbox(page, "q1_n");
  expect(note![0]).toBeGreaterThan(ZONE_X + 600); // the note in `visuel`, beside the texts
  expect(note![0] + note![2]).toBeLessThanOrEqual(ZONE_X + 1232 + 8); // (its shadow)
  // nothing drawn reduced: the API wrapped every line in its zone
  await expect(page.locator(".lesson-frame > svg.board [data-fit]")).toHaveCount(0);
});

test("R25: a real aside stays in its card, wrapped in its width", async ({ page }) => {
  const mini = [
    { do: "draw", el: { type: "text", id: "q1_t", text: "La pente est nulle en bas de la vallée." } },
    { do: "draw", el: { type: "text", id: "q1_r", text: LONG, zone: "aparte" } },
    // R27: `visuel` holds something (else a lone card goes beside the texts, in `visuel`)
    { do: "draw", el: { type: "note", id: "q1_n", title: "La vallée", lines: ["Une parabole en U."] } },
  ];
  await open(page, { forme: "tableau", cutForBoard: true, hand: "Je te le montre au tableau.", miniDo: mini, voice: 2 }, 1, true);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await page.waitForTimeout(600);
  await ask(page, "montre-moi la vallée au tableau");
  await expect(page.locator('[data-el="q1_r"]').first()).toBeVisible({ timeout: 60_000 });
  await page.waitForTimeout(700);
  await page.screenshot({ path: "e2e/captures/r25-aparte.png" });
  const r = await bbox(page, "q1_r");
  expect(r![0]).toBeGreaterThan(ZONE_X + 1232); // the card in `aparte`
  expect(r![0] + r![2]).toBeLessThanOrEqual(ZONE_X + 1576 + 2); // its text inside the card
  await expect(page.locator(".lesson-frame > svg.board [data-fit]")).toHaveCount(0);
});

test("R25: « Encore plus simple »: no « Petite pause » while the answer is prepared", async ({ page }) => {
  await open(page, { holdAfter: "q1" }, 10);
  const text = page.locator(".lesson-frame [data-content='t_enonce']");
  await expect(text).toBeVisible({ timeout: 30_000 });
  await page.locator('[data-action="play"]').click(); // paused, as in A1's test, to click
  await page.waitForTimeout(1600);
  const f = (await frame(page).boundingBox())!;
  await page.mouse.move(f.x + f.width / 2, f.y + f.height * 0.25);
  await page.mouse.wheel(0, -3000);
  await expect.poll(async () => (await text.boundingBox())!.y).toBeGreaterThan(f.y + 60);
  await page.locator('[data-action="play"]').click(); // playing again
  const b = (await text.boundingBox())!;
  await page.mouse.click(b.x + b.width / 3, b.y + b.height / 2);
  await page.locator("[data-block-bar='t_enonce'] [data-block-action='simple']").click();
  await expect.poll(async () => (await calls(page)).some((c) => c.kind === "bloc"), { timeout: 10_000 }).toBe(true);
  // the answer is being prepared (its mini-step held by the fake): never the card meanwhile
  for (let i = 0; i < 12; i++) {
    await expect(page.getByTestId("pause-card")).toHaveCount(0);
    await page.waitForTimeout(250);
  }
  await page.screenshot({ path: "e2e/captures/r25-encore-plus-simple.png" });
  await expect(frame(page)).toHaveAttribute("data-step", "q1", { timeout: 60_000 });
  await expect(page.getByTestId("pause-card")).toHaveCount(0);
});
