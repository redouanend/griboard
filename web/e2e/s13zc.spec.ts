// S13zc: the plan follows the student (S13zb, point 1): a correction rewrites the rest of the
// plan; the annex page (size, no black screen, a question at its end, « On reprend ? » stopped
// by typing); a question after the end of the lesson.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Raw, type Step } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill(text);
  await bar.getByRole("button", { name: "Envoyer" }).click();
}

/** The reservoir lesson told as « the sum of a geometric sequence from U_0 ». */
async function suites(page: Page): Promise<Raw> {
  const raw = await reservoir(page);
  const titles = ["Somme à partir de U_0", "La raison q", "Le premier terme", "Formule de la somme", "Un exemple", "À toi", "Conclusion"];
  raw.header.title = "Somme d'une suite géométrique";
  raw.header.plan = raw.header.plan.map((p, i) => ({ ...p, title: titles[i] }));
  return raw;
}

const NEW = [
  { id: "s2", title: "Somme à partir de U_p", kind: "explain", dur: 40 },
  { id: "s3", title: "Un exemple à partir de U_p", kind: "explain", dur: 40 },
];
// as `FilGenerator.replan` writes it: the first beat strikes the useless lines, writes the new ones
const STEPS: Step[] = [
  {
    id: "s2",
    kind: "explain",
    beats: [
      { say: "Je barre ce qui ne sert plus et j'écris la nouvelle suite du programme.", do: [{ do: "strike", ids: ["g_prog"], items: [1, 2, 3, 4, 5, 6] }, { do: "draw", el: { type: "list", id: "g_prog2", ordered: true, aside: true, items: NEW.map((p) => p.title) } }] },
      { say: "À partir de U_p, la somme compte n moins p plus un termes.", do: [{ do: "draw", el: { type: "text", id: "s2_up", text: "S = U_p + … + U_n" } }] },
    ],
  } as unknown as Step,
  { id: "s3", kind: "explain", beats: [{ say: "Un exemple avec p égal à deux.", do: [{ do: "draw", el: { type: "text", id: "s3_ex", text: "p = 2" } }] }] } as unknown as Step,
];

test("S13zc: « non, à partir de U_p » strikes the useless lines, writes the new ones, the next step follows", async ({ page }) => {
  const raw = await suites(page);
  const said = "D'accord, on part de U_p : je change la suite du programme.";
  await fakeFil(page, { raw, hand: said, replan: { plan: NEW, steps: STEPS } });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  // the step after s1 is prepared in advance (the old s2)
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite" && c.after === "s1").length, { timeout: 30_000 }).toBe(1);
  await ask(page, "non, je veux à partir de U_p");
  await expect(page.getByTestId("hand-reply")).toContainText("je change la suite", { timeout: 15_000 });
  // the prepared step is thrown away: the next one asked again at once
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite" && c.after === "s1").length, { timeout: 15_000 }).toBe(2);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await expect(page.locator('[data-strike="g_prog-items"] path').first()).toBeVisible({ timeout: 30_000 });
  await expect(page.locator('[data-el="g_prog2"]')).toContainText("Un exemple", { timeout: 30_000 });
  await expect(page.locator('[data-el="s2_up"]')).toBeVisible({ timeout: 30_000 });
  // the old step 2 never shown
  await expect(page.locator('[data-el="water"]')).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/s13zc-plan.png" });
  await expect(frame(page)).toHaveAttribute("data-step", "s3", { timeout: 120_000 });
});

/** Watches each frame: an annex page (being written, or there) never shown without the dimmed
 * notebook, nor the dimming without the page; the window never faded. */
async function watchOpening(page: Page) {
  await page.evaluate(() => {
    const w = window as unknown as { __bad: string[]; __seen: number };
    w.__bad = [];
    w.__seen = 0;
    const tick = () => {
      const frame = document.querySelector(".lesson-frame");
      const page = !!document.querySelector('[data-testid="annex-pending"]') || frame?.getAttribute("data-annex") === "1";
      const dim = !!document.querySelector('[data-testid="annex-dim"], [data-testid="annex-backdrop"]');
      if (page) w.__seen++;
      if (page !== dim) w.__bad.push(`page ${page} dim ${dim}`);
      const board = frame?.querySelector(":scope > svg.board");
      if (page && board && Number(getComputedStyle(board).opacity) < 0.99) w.__bad.push(`opacity ${getComputedStyle(board).opacity}`);
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  });
}

test("S13zc: the annex page opens with the dimming, at ≈ 85 %; a key typed cancels « On reprend ? », a question there is answered", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, formes: ["tableau", "orale"], hand: "Parce que la pente change.", voice: 1, miniHold: false });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  await watchOpening(page);
  await ask(page, "Pourquoi un cône ?");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 60_000 });
  const win = await frame(page).locator(":scope > svg.board").boundingBox();
  const all = await frame(page).boundingBox();
  expect(win!.width / all!.width).toBeGreaterThan(0.8);
  expect(win!.width / all!.width).toBeLessThan(0.9);
  await page.screenshot({ path: "e2e/captures/s13zc-annexe.png" });
  const watched = await page.evaluate(() => {
    const w = window as unknown as { __bad: string[]; __seen: number };
    return { __bad: [...new Set(w.__bad)], __seen: w.__seen };
  });
  expect(watched.__seen).toBeGreaterThan(0);
  expect(watched.__bad).toEqual([]);
  // the end of the page: « On reprend ? »; a key typed in the bar cancels the countdown
  const resume = page.getByTestId("resume-ask");
  await expect(resume).toBeVisible({ timeout: 60_000 });
  const input = page.getByTestId("answer-bar").getByLabel("Ta question");
  await expect(resume).toContainText(/\d s/);
  await input.click();
  await page.keyboard.press("P");
  await expect(resume).not.toContainText(/\d s/);
  await page.waitForTimeout(6_500);
  await expect(frame(page)).toHaveAttribute("data-annex", "1");
  await expect(resume).toBeVisible();
  // the question there goes through the intervention, as anywhere else
  await input.fill("Pourquoi la pente change ?");
  await input.press("Enter");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").length, { timeout: 15_000 }).toBe(2);
  await expect(page.getByTestId("hand-reply")).toContainText("la pente change", { timeout: 15_000 });
});

test("S13zc: after the end of the lesson, a question is still answered: aloud, then on an annex page", async ({ page }) => {
  const raw = await reservoir(page);
  raw.steps = raw.steps.slice(0, 1);
  raw.header.plan = raw.header.plan.slice(0, 1);
  await fakeFil(page, { raw, formes: ["orale", "tableau"], hand: "Parce que le cône s'élargit vers le haut.", voice: 1 });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 120_000 });
  await page.screenshot({ path: "e2e/captures/s13zc-fin.png" });
  // written: answered aloud
  await ask(page, "Pourquoi un cône ?");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").length, { timeout: 15_000 }).toBe(1);
  await expect(page.getByTestId("hand-reply")).toContainText("s'élargit", { timeout: 15_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 60_000 });
  // again: answered on an annex page, then the end again
  await ask(page, "Et si le réservoir était un cylindre ?");
  await expect(frame(page)).toHaveAttribute("data-annex", "1", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "q1");
  await page.screenshot({ path: "e2e/captures/s13zc-fin-annexe.png" });
  // « On reprend ? » at its end, then the end of the lesson again
  await page.getByRole("button", { name: "On reprend", exact: true }).click({ timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-annex", "0");
});
