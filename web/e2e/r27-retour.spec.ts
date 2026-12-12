// R27 (test of 12/12, `docs/retours/essai-1212/RETOURS.md`): going back to a step breaks nothing.
// « Retourne à l'étape N » keeps the title and « Au programme », plays step N as first written
// (never the answers of the interventions again), its question waits for a new answer; what an
// intervention wrote stays on the board, each answer zone with a small cross to take it away.
// A change of programme while a question is awaited no longer crashes the page (feedback 9).
// Lesson « au fil » simulated (`fil-fake`), the layout by the local API: nothing paid.
// Run alone: `npx playwright test e2e/r27-retour.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, release, reservoir, type Ev, type Fake, type Step } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const bar = (page: Page) => page.getByTestId("answer-bar");

test.use({ viewport: { width: 1280, height: 720 } });

async function open(page: Page, fake: Partial<Fake>, speed = 10, deroule = "", endAsk = false) {
  const raw = await reservoir(page);
  if (endAsk) {
    // R27 (7): a question at the end of a step with beats (Gribou cuts in on its last word)
    const s2 = raw.steps.find((st) => st.id === "s2") as Step & { kind?: string };
    const s3 = raw.steps.find((st) => st.id === "s3") as Step;
    s2.question = s3.question;
    s2.kind = "question";
    (raw.header.plan.find((x) => x.id === "s2") as { kind?: string }).kind = "question";
    raw.steps = raw.steps.filter((st) => st.id !== "s3");
    raw.header.plan = raw.header.plan.filter((x) => x.id !== "s3");
  }
  (raw.header as Record<string, unknown>).quatre_zones = true; // T4, as the lessons of 12/12
  await fakeFil(page, { raw, ...fake });
  await page.goto(`/lecon/nouvelle?enonce=x&vitesse=${speed}${deroule ? `&deroule=${deroule}` : ""}`);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
}

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  await bar(page).getByLabel("Ta question").fill(text);
  await bar(page).getByRole("button", { name: "Envoyer" }).click();
}

async function answer(page: Page, text: string) {
  await bar(page).locator("input").fill(text);
  await bar(page).locator('[data-action="send"]').click();
}

const shownIds = (page: Page) =>
  page.locator(".lesson-frame > svg.board [data-el]").evaluateAll((els) => [...new Set(els.map((e) => e.getAttribute("data-el") ?? ""))]);

// as `FilGenerator.replan` for another notion: the old « Au programme » wiped, the new one written
const REPLAN_BEAT = {
  say: "J'efface l'ancien programme et j'écris le nouveau.",
  do: [
    { do: "erase", ids: ["g_prog_t", "g_prog"] },
    { do: "draw", el: { type: "text", id: "g_prog2_n", text: "**Au programme**", aside: true } },
    { do: "draw", el: { type: "list", id: "g_prog2", ordered: true, aside: true, start: 3, items: ["La dérivée seconde", "Un exemple", "À toi"] } },
  ],
};
const NEW: Step[] = [
  { id: "s8", kind: "explain", beats: [REPLAN_BEAT, { say: "La dérivée seconde, c'est la dérivée de la dérivée.", do: [{ do: "section", title: "La dérivée seconde" }, { do: "draw", el: { type: "text", id: "s8_t", text: "On dérive deux fois." } }] }] } as unknown as Step,
  { id: "s9", kind: "explain", beats: [{ say: "Un exemple : f de x égale x au cube.", do: [{ do: "section", title: "Un exemple" }, { do: "draw", el: { type: "text", id: "s9_t", text: "f(x) = x³" } }] }] } as unknown as Step,
  { id: "s10", kind: "explain", beats: [{ say: "À toi maintenant.", do: [{ do: "section", title: "À toi" }, { do: "draw", el: { type: "text", id: "s10_t", text: "Calcule f''(x)." } }] }] } as unknown as Step,
];
const NEW_PLAN = [
  { id: "s8", title: "La dérivée seconde", kind: "explain", dur: 20 },
  { id: "s9", title: "Un exemple", kind: "explain", dur: 20 },
  { id: "s10", title: "À toi", kind: "explain", dur: 20 },
];

test("R27 (9): a new programme while the question is awaited: no crash, the new steps play", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await open(page, {
    formes: ["tableau", "orale"],
    replanAt: 2,
    cutForBoard: true,
    verdicts: [{ type: "question" }] as Ev[],
    hand: "D'accord, je t'explique la dérivée seconde.",
    replan: { plan: NEW_PLAN, steps: NEW, titre: "La dérivée seconde", cut: true },
  });
  // first, an answer written on the board (a zone « Ta question »), as in the test of 12/12
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await ask(page, "comment on calcule la pente ?");
  await expect(page.locator('[data-el="q1_t"]').first()).toBeVisible({ timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await answer(page, "explique-moi la dérivée double");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "intervention").length, { timeout: 15_000 }).toBe(2);
  await expect(frame(page)).toHaveAttribute("data-step", "s8", { timeout: 60_000 });
  await expect(page.locator('[data-el="s8_t"]').first()).toBeVisible({ timeout: 30_000 });
  await page.screenshot({ path: "e2e/captures/r27-nouveau-programme.png" });
  // the header counts the new programme after the steps before it (s1, s2, s3), as the board
  await expect(page.getByText(/Étape 4 sur 6/).first()).toBeVisible();
  expect(errors).toEqual([]);
  await expect(page.getByText("Application error")).toHaveCount(0);
});

test("R27 (9): the step being played cut before the beat already reached: no crash", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await open(page, { hand: "D'accord, la dérivée seconde.", handDelay: 2500, replan: { plan: NEW_PLAN, steps: NEW, titre: "La dérivée seconde", cut: true, cutBeat: 0 }, holdAfter: "s2" }, 4, "expose");
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await expect.poll(async () => Number(await frame(page).getAttribute("data-seg")), { timeout: 60_000 }).toBeGreaterThanOrEqual(8);
  await ask(page, "explique-moi la dérivée double");
  // the new step is not written yet: the lesson cut under the beat being played
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite" && c.after === "s2").length, { timeout: 20_000 }).toBeGreaterThan(1);
  await page.waitForTimeout(1500);
  expect(errors).toEqual([]);
  await release(page);
  // the new programme starts from its beginning (its first beat rewrites « Au programme »)
  await expect(page.locator('[data-el="g_prog2"]').first()).toBeVisible({ timeout: 30_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s8", { timeout: 60_000 });
  expect(errors).toEqual([]);
  await expect(page.getByText("Application error")).toHaveCount(0);
});

/** The lesson until s4, with an answer on the board during s2 (q1, s2 cut: q1t) and the question
 * of s3 answered right. */
async function atStep4(page: Page) {
  await open(page, { forme: "tableau", cutForBoard: true, hand: "Je te le montre au tableau.", verdicts: [{ verdict: "juste", by: "code", missing: "", relance: "Bien vu !" }, { verdict: "juste", by: "code", missing: "", relance: "Encore bien vu !" }] as Ev[] }, 6);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 120_000 });
  await ask(page, "montre-moi un exemple au tableau");
  await expect(page.locator('[data-el="q1_t"]').first()).toBeAttached({ timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await answer(page, "elle diminue");
  await expect(page.getByTestId("verdict")).toHaveText("Bien vu !");
  await expect(frame(page)).toHaveAttribute("data-step", "s4", { timeout: 60_000 });
}

test("R27 (5, 6, 7, 8): « retourne à l'étape 2 »: title and programme kept, the answer zone stays, never played again, the question waits again", async ({ page }) => {
  await atStep4(page);
  expect(await shownIds(page)).toEqual(expect.arrayContaining(["g_titre", "g_prog", "q1_t"]));
  await ask(page, "Retourne à l'étape 2");
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 20_000 });
  await page.waitForTimeout(400);
  await page.screenshot({ path: "e2e/captures/r27-retour-etape2.png" });
  // the title, « Au programme » and the answer of the intervention are still on the board
  const ids = await shownIds(page);
  expect(ids).toEqual(expect.arrayContaining(["g_titre", "g_prog", "q1_t"]));
  expect(ids).not.toContain("s4_" as never);
  // step 2 again, then the question of s3: never the answer zone q1 played again
  const seen = new Set<string>();
  await expect
    .poll(async () => {
      seen.add((await frame(page).getAttribute("data-step")) ?? "");
      return `${await frame(page).getAttribute("data-step")}:${await frame(page).getAttribute("data-status")}`;
    }, { timeout: 90_000, intervals: [100] })
    .toBe("s3:waiting");
  expect(seen.has("q1")).toBe(false);
  // the question waits for a new answer: no verdict, no answer of before
  await expect(page.getByTestId("verdict")).toHaveCount(0);
  await expect(bar(page).locator("input")).toHaveValue("");
  await page.screenshot({ path: "e2e/captures/r27-question-rejouee.png" });
  await answer(page, "elle diminue encore");
  await expect(page.getByTestId("verdict")).toHaveText("Encore bien vu !");
  const judged = (await calls(page)).filter((c) => c.kind === "reponse");
  expect(judged.map((c) => [c.step, c.attempt])).toEqual([["s3", 1], ["s3", 1]]);
  const told = (await calls(page)).filter((c) => c.kind === "ordre");
  expect(told).toHaveLength(1);
});

test("R27 (3): the cross of an answer zone takes it off the board and out of the copy kept", async ({ page }) => {
  await atStep4(page);
  const zone = page.locator('.lesson-frame > svg.board g[data-annex="q1"]');
  await expect(zone).toHaveCount(1);
  const cross = page.locator('[data-annex-x="q1"]');
  await expect(cross).toHaveCSS("opacity", "0"); // discreet: shown on hover or with the keyboard
  await page.getByRole("button", { name: "Vue d'ensemble" }).click();
  await page.waitForTimeout(900);
  const box = await cross.boundingBox();
  expect(box).not.toBeNull();
  await page.mouse.move(box!.x - 60, box!.y + 80); // inside the zone
  await expect(cross).toHaveClass(/\bon\b/);
  await expect(cross).toHaveCSS("opacity", "0.85");
  await page.screenshot({ path: "e2e/captures/r27-croix.png" });
  await cross.focus();
  await page.keyboard.press("Enter");
  await expect(zone).toHaveCount(0);
  await expect(page.locator('[data-el="q1_t"]')).toHaveCount(0);
  const kept = await page.evaluate(() => {
    const key = Object.keys(localStorage).find((k) => k.startsWith("griboard.lecon."));
    return key ? (JSON.parse(localStorage.getItem(key) ?? "{}") as { steps?: { id: string }[] }).steps?.map((s) => s.id) : null;
  });
  expect(kept).not.toBeNull();
  expect(kept).not.toContain("q1");
  expect(kept).toContain("s2"); // the step it was asked in stays
  await page.screenshot({ path: "e2e/captures/r27-croix-apres.png" });
});

test("R27 (6): a page « Ta question » with one card writes it beside its texts, not alone at the far right", async ({ page }) => {
  const mini = [
    { do: "draw", el: { type: "text", id: "q1_f", text: "pente $= \\dfrac{9 - 4}{3 - 2}$" } },
    { do: "draw", el: { type: "text", id: "q1_g", text: "$= \\dfrac{5}{1} = 5$" } },
    { do: "draw", el: { type: "text", id: "q1_c", text: "Calcul de la pente de la sécante AB", zone: "aparte" } },
  ];
  await open(page, { forme: "tableau", cutForBoard: true, hand: "Je te le montre au tableau.", miniDo: mini, voice: 2 }, 1, "expose");
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
  await page.waitForTimeout(600);
  await ask(page, "comment on calcule la pente de la sécante ?");
  await expect(page.locator('[data-el="q1_c"]').first()).toBeVisible({ timeout: 60_000 });
  await page.waitForTimeout(900);
  await page.screenshot({ path: "e2e/captures/r27-ta-question.png" });
  const x = await page.evaluate(() => {
    const el = document.querySelector('.lesson-frame svg.board [data-el="q1_c"]') as SVGGraphicsElement | null;
    return el?.getBBox().x ?? null;
  });
  expect(x).not.toBeNull();
  expect(x!).toBeLessThan(1760 + 1232); // in `visuel`, never in the narrow column far right
});

for (const gribou of [false, true]) test(`R27 (7): the reaction to the answer comes first, then « Au programme » is ticked and the next step starts (${gribou ? "Gribou asks" : "the tutor asks"})`, async ({ page }) => {
  if (!gribou) await page.addInitScript(() => localStorage.setItem("griboard.reglages", JSON.stringify({ gribou: false })));
  // the question at the end of a step with beats (Gribou cuts in on its last word), the verdict
  // of the model slow (3 s), as in the test of 12/12 (2 h 14)
  await open(page, { voice: 1, verdictDelay: 3000, verdicts: [{ verdict: "juste", by: "modele", missing: "", relance: "Bien vu, elle diminue !" }] as Ev[] }, 10, "", true);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s2");
  const t0 = Date.now();
  await answer(page, "elle diminue");
  // while it is judged: no « Continuer » to go on before the reaction (before R27 it was there:
  // a key pressed then, Space to talk or Enter, ticked the programme and started the next step
  // while the reaction was still to come)
  for (let k = 1; k <= 5; k++) {
    await page.waitForTimeout(300);
    expect(await page.locator('[data-action="continue"]').count(), `${k * 300} ms after the answer`).toBe(0);
  }
  const steps: { at: number; step: string; verdict: boolean }[] = [];
  await expect
    .poll(async () => {
      const step = (await frame(page).getAttribute("data-step")) ?? "";
      steps.push({ at: Date.now() - t0, step, verdict: (await page.getByTestId("verdict").count()) > 0 });
      return step;
    }, { timeout: 30_000, intervals: [100] })
    .toBe("s4");
  const left = steps.find((s) => s.step !== "s2");
  const judged = steps.find((s) => s.verdict);
  expect(judged, JSON.stringify(steps)).toBeDefined();
  expect(left!.at, JSON.stringify(steps)).toBeGreaterThanOrEqual(3000);
  expect(judged!.at).toBeLessThanOrEqual(left!.at);
  if (gribou) expect(await page.evaluate(() => (window as unknown as { __gribouSaid?: string[] }).__gribouSaid)).toContain("juste");
});
