// R31 (feedback of 12/12, 2 h 14): an answer given by a click on a choice is judged on the spot,
// without any sentence of the model. Before the programme is ticked and the lesson goes on, the
// tutor (or Gribou, when it asked) says a short cached phrase by verdict, its text shown under
// the board; then the lesson goes on as before (a wrong one: its solution, then the next step).
// Lesson « au fil » simulated (`fil-fake`), the tutor's phrases by the local API (fake voice):
// nothing paid. Run alone: `npx playwright test e2e/r31-choix.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const TUTOR = { id: "lea", name: "Léa", gender: "f", color: "#B4497A", relances: { bonne: 4, presque: 3, erreur: 4, accueil: 4 } };

test.use({ viewport: { width: 1280, height: 720 } });

type Mark = { at: number; what: string; value: string };

/** Records, in order: each step played (`data-step`), each reaction shown, each sound played. */
async function watch(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as { __marks: { at: number; what: string; value: string }[] };
    w.__marks = [];
    const mark = (what: string, value: string) => w.__marks.push({ at: performance.now(), what, value });
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      mark("son", this.src.slice(0, 80));
      return play.call(this);
    };
    let step = "";
    let line = "";
    const look = () => {
      const s = document.querySelector(".lesson-frame")?.getAttribute("data-step") ?? "";
      if (s !== step) mark("etape", (step = s));
      const r = document.querySelector('[data-testid="reaction-subtitle"], [data-testid="gribou-subtitle"]');
      const t = r?.textContent?.replace(/\s+/g, " ").trim() ?? "";
      if (t !== line) {
        line = t;
        if (t) mark(r?.getAttribute("data-testid") === "reaction-subtitle" ? "reaction" : "gribou", t);
      }
    };
    new MutationObserver(look).observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
  });
}

async function atChoice(page: Page, gribou: boolean, voice: boolean) {
  const settings = { gribou, ...(voice ? {} : { voice: false }) };
  await page.addInitScript((s) => localStorage.setItem("griboard.reglages", JSON.stringify(s)), settings);
  await watch(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, tutor: TUTOR, ...(voice ? { voice: 1 } : {}) });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await page.waitForTimeout(gribou ? 2500 : 1200); // Gribou asks first
}

async function clickAndFollow(page: Page, index: number, shot: string): Promise<Mark[]> {
  const t0 = await page.evaluate(() => performance.now());
  await page.locator(".lesson-frame [data-choice='" + index + "']").first().click();
  await page.waitForTimeout(600);
  await expect(page.locator('[data-testid="reaction-subtitle"], [data-testid="gribou-subtitle"]').first()).toBeVisible();
  await page.screenshot({ path: `e2e/captures/r31-${shot}.png` });
  await expect(frame(page)).toHaveAttribute("data-step", "s4", { timeout: 60_000 });
  const marks = await page.evaluate(() => (window as unknown as { __marks: Mark[] }).__marks);
  return marks.filter((m) => m.at >= t0).map((m) => ({ ...m, at: Math.round(m.at - t0) }));
}

for (const [index, right] of [[1, true], [0, false]] as const) {
  test(`R31: a ${right ? "right" : "wrong"} choice clicked: the tutor reacts (said, shown) before the step changes`, async ({ page }) => {
    await atChoice(page, false, true);
    const marks = await clickAndFollow(page, index, right ? "juste" : "faux");
    const log = JSON.stringify(marks);
    const reaction = marks.findIndex((m) => m.what === "reaction");
    const next = marks.findIndex((m) => m.what === "etape" && m.value !== "s3");
    expect(reaction, log).toBeGreaterThanOrEqual(0);
    expect(next, log).toBeGreaterThan(reaction);
    expect(marks[reaction].value, log).toMatch(/^Léa /);
    // said: its sound (cached at the start of the lesson) plays at once, before the step changes
    const sound = marks.findIndex((m) => m.what === "son" && m.value.includes("/api/voix/lecon/"));
    expect(sound, log).toBeGreaterThanOrEqual(0);
    expect(sound, log).toBeLessThan(next);
    expect(Math.abs(marks[sound].at - marks[reaction].at), log).toBeLessThan(300);
    // its text is that of a reaction by verdict of the tutor (tuteurs.toml)
    const ok = /Bravo|juste|Très bien|Parfait/;
    const ko = /pas tout à fait|pas encore|pas la bonne/i;
    expect(marks[reaction].value, log).toMatch(right ? ok : ko);
    // the green / red loops of T4 are there while it is said
    console.log(`R31 ${right ? "juste" : "faux"} : ${log}`);
  });
}

test("R31: the voice off: the reaction is read (its text shown) before the step changes", async ({ page }) => {
  await atChoice(page, false, false);
  const marks = await clickAndFollow(page, 0, "sans-voix");
  const log = JSON.stringify(marks);
  const reaction = marks.findIndex((m) => m.what === "reaction");
  const next = marks.findIndex((m) => m.what === "etape" && m.value !== "s3");
  expect(reaction, log).toBeGreaterThanOrEqual(0);
  expect(next, log).toBeGreaterThan(reaction);
  expect(marks[next].at - marks[reaction].at, log).toBeGreaterThanOrEqual(900); // left to read
});

test("R31: Gribou asked: Gribou reacts before the step changes, the tutor does not react too", async ({ page }) => {
  await atChoice(page, true, true);
  const marks = await clickAndFollow(page, 1, "gribou");
  const log = JSON.stringify(marks);
  const reaction = marks.findIndex((m) => m.what === "gribou" && /Trop fort|Presque/.test(m.value));
  const next = marks.findIndex((m) => m.what === "etape" && m.value !== "s3");
  expect(reaction, log).toBeGreaterThanOrEqual(0);
  expect(next, log).toBeGreaterThan(reaction);
  expect(marks.some((m) => m.what === "reaction"), log).toBe(false);
});
