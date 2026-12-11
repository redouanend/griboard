// Lesson « au fil » (S08k2) on /lecon/nouvelle: the calls to the API that writes the lesson
// (POST /generation/fil, …/suite, …/question) are simulated in the browser (no model called):
// a small fake server gives the steps of the « reservoir » example one by one. The steps
// received are prepared by the real API (/scenario/preparer?partiel=1, with what was played).
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, release, reservoir, type Step } from "./fil-fake";
import { openMore } from "./more";

const frame = (page: Page) => page.locator(".lesson-frame");

test.use({ viewport: { width: 1280, height: 720 } });

test("interactive: a step is asked when the one before starts; a wrong answer gets it rewritten", async ({ page }) => {
  const raw = await reservoir(page);
  const s4 = raw.steps.find((s) => s.id === "s4")!;
  const again: Step = { ...s4, beats: s4.beats.map((b, i) => (i === 0 ? { ...b, say: "Reprenons autrement : le rayon suit la hauteur." } : b)) };
  await fakeFil(page, { raw, rewrite: { s3: again } });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  const start = (await calls(page))[0];
  expect(start).toMatchObject({ kind: "start", statement: "Un réservoir conique se remplit…", fil_mode: "interactif" });
  await expect(page.locator('.fil-mode [data-mode="interactif"]')).toHaveAttribute("aria-pressed", "true");

  await begin(page);
  // s1 starts: s2 is asked at once (one step ahead)
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite").map((c) => c.after)).toContain("s1");
  // the question of s3: a wrong choice; S11e: no « Continuer », the lesson goes on by itself
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await page.waitForTimeout(1600);
  await page.locator(".lesson-frame [data-choice='0']").click();
  await expect(page.locator(".answer-bar .ko")).toBeVisible();
  await expect(page.locator('[data-action="continue"]')).toHaveCount(0);
  await expect(frame(page)).not.toHaveAttribute("data-status", "waiting", { timeout: 10_000 });
  // the call after the answer carries it; the step after comes back rewritten
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite" && c.after === "s3").length).toBe(2);
  const last = (await calls(page)).filter((c) => c.after === "s3").pop()!;
  expect(last.events).toContainEqual({ step: "s3", kind: "reponse", text: "augmente", correct: false });
  // a wrong answer: its solution is shown (it keeps its place in the notebook)
  await expect.poll(async () => {
    const prep = await page.evaluate(() => (window as unknown as { __prep: { fil?: { sans_solution: string[] } }[] }).__prep);
    return prep.at(-1)?.fil?.sans_solution;
  }).toEqual([]);
  await expect(frame(page)).toHaveAttribute("data-step", "s4", { timeout: 60_000 });
  await openMore(page);
  await page.getByRole("button", { name: "Historique" }).click();
  await expect(page.locator(".panel.history")).toContainText("Reprenons autrement", { timeout: 30_000 });
  await page.screenshot({ path: "e2e/captures/fil-reecrite.png" });
});

test("exposé: chosen in the form, changed in the top bar (the next step is asked again)", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await page.goto("/lecon/nouvelle");
  const form = page.getByTestId("live-form");
  await expect(form).toBeVisible({ timeout: 60_000 });
  await form.locator("textarea").fill("Un réservoir conique se remplit…");
  await form.getByText("J'écoute").click();
  await page.screenshot({ path: "e2e/captures/nouvelle-formulaire.png" });
  await form.locator('[data-action="live-start"]').click();
  await expect(page).toHaveURL(/deroule=expose/);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  expect((await calls(page))[0]).toMatchObject({ kind: "start", fil_mode: "expose", mode: "exercise", level: "" });
  await expect(page.locator('.fil-mode [data-mode="expose"]')).toHaveAttribute("aria-pressed", "true");
  await begin(page);
  // S11g2: the opening (« Bonjour », « Au programme ») is said first, then s1 asks for s2
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite").length, { timeout: 60_000 }).toBe(1);
  await page.locator('.fil-mode [data-mode="interactif"]').click();
  await expect(page.locator('.fil-mode [data-mode="interactif"]')).toHaveAttribute("aria-pressed", "true");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite").pop()).toMatchObject({ after: "s1", mode: "interactif" });
});

test("a typed question: a mini-step after the step being played, then the lesson goes on", async ({ page }) => {
  const raw = await reservoir(page);
  // S08l: the step after the mini-step is held, so the lesson waits on it (at speed 10 it
  // lasts a fraction of a second: the check could miss it); S13b: through …/intervention
  await fakeFil(page, { raw, holdAfter: "q1", forme: "tableau" });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 30_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 }); // past the opening
  await page.keyboard.press("c"); // S13e: no « J'ai une question » button: typing opens the bar
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill("Pourquoi un cône ?");
  await bar.getByRole("button", { name: "Envoyer" }).click();
  await expect.poll(async () => (await calls(page)).find((c) => c.kind === "intervention"), { timeout: 15_000 }).toMatchObject({ after: "s1", text: "Pourquoi un cône ?" });
  // the mini-step plays after s1, then the step after it is asked after the mini-step
  await expect(frame(page)).toHaveAttribute("data-step", "q1", { timeout: 60_000 });
  // S13d: a mini-step is not a step of the plan: the label stays on step 1, « · Question »
  await expect(page.getByTestId("step-label")).toContainText("Étape 1 sur");
  await expect(page.getByTestId("step-label")).toContainText("· Question");
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite").map((c) => c.after)).toContain("q1");
  await release(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  await page.screenshot({ path: "e2e/captures/fil-question.png" });
});

// S13c: the steps played, in turn (`id@time`): a mini-step at speed 10 lasts a fraction of a
// second, too short for the polling of toHaveAttribute
async function recordSteps(page: Page) {
  await page.addInitScript(() => {
    const seen: string[] = [];
    (window as unknown as { __steps: string[] }).__steps = seen;
    setInterval(() => {
      const f = document.querySelector(".lesson-frame");
      const id = f?.getAttribute("data-step");
      if (id && (!seen.length || seen[seen.length - 1].split("@")[0] !== id)) seen.push(`${id}@${f?.getAttribute("data-time")}`);
    }, 20);
  });
}
const played = async (page: Page) => (await page.evaluate(() => (window as unknown as { __steps: string[] }).__steps)).map((s) => {
  const [id, t] = s.split("@");
  return { id, t: Number(t) };
});

test("« Explique-moi autrement »: the step is cut after the beat being played, the mini-step plays at once", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, holdAfter: "q1t", voice: 1 });
  await recordSteps(page);
  // S13ze: at `vitesse=10` a beat of s1 lasted ≈ 0.15 s: on a slow machine the click came after
  // its beat 0, sometimes after its last beat (no cut at all). Slower, and the cut is checked
  // at the beat the click really came at (0 or 1 of the 3: the step is cut either way)
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=3");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 30_000 });
  await openMore(page); // C1: « Explique-moi autrement » sits in the menu « ⋯ »
  await page.locator('[data-action="other"]').click();
  await expect.poll(async () => (await calls(page)).find((c) => c.kind === "autrement")).toMatchObject({ after: "s1" });
  expect([0, 1]).toContain((await calls(page)).find((c) => c.kind === "autrement")?.beat);
  // the head of s1 (to that beat) ends, then q1 at once, then the rest q1t (s1 is not played again)
  await expect.poll(async () => (await played(page)).map((p) => p.id), { timeout: 60_000 }).toEqual(["accueil", "programme", "s1", "q1", "q1t"]);
  const steps = await played(page);
  expect(steps.map((p) => p.t)).toEqual([...steps.map((p) => p.t)].sort((x, y) => x - y)); // nothing played again
  await expect.poll(async () => (await calls(page)).filter((c) => c.kind === "suite").map((c) => c.after)).toContain("q1t");
  // the voice of s1 cut at the same beat: its rest is not asked again (q1, new, is)
  const voiced = await page.evaluate(() => (window as unknown as { __voix?: string[] }).__voix ?? []);
  expect(voiced).toContain("q1");
  expect(voiced).not.toContain("q1t");
  expect(voiced.filter((v) => v === "s1")).toHaveLength(1);
  await release(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  // A2: back on the notebook; the answer stays where it was written, in its zone of the board
  await expect(frame(page)).toHaveAttribute("data-annex", "0");
  await expect(frame(page).locator(":scope > svg.board g[data-annex='q1'][data-zone='1'] [data-annex-title='Autrement']")).toHaveCount(1);
  // the plan shows the mini-step and the rest of the step
  const prep = await page.evaluate(() => (window as unknown as { __prep: { header: { plan: { id: string; title: string }[] } }[] }).__prep);
  const plan = prep[prep.length - 1].header.plan;
  expect(plan.map((p) => p.id).slice(2, 6)).toEqual(["s1", "q1", "q1t", "s2"]);
  expect(plan.find((p) => p.id === "q1")?.title).toBe("Autrement");
});

// S13b/S13c, A1: the actions on a block of the notebook (click → menu → « Montre un exemple »)
test("click a block: its menu, « Montre un exemple » gives a mini-step in an answer zone", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, holdAfter: "q1" });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  const text = page.locator(".lesson-frame [data-content='t_enonce']");
  await expect(text).toBeVisible({ timeout: 30_000 });
  await page.locator('[data-action="play"]').click(); // paused: the block stays under the mouse
  await page.waitForTimeout(1600);
  // back to the top of the notebook (the camera went down)
  const f = (await frame(page).boundingBox())!;
  await page.mouse.move(f.x + f.width / 2, f.y + f.height * 0.25);
  await page.mouse.wheel(0, -3000);
  await expect.poll(async () => (await text.boundingBox())!.y).toBeGreaterThan(f.y + 60);
  const b = (await text.boundingBox())!;
  await page.mouse.click(b.x + b.width / 3, b.y + b.height / 2); // A1: a click opens the menu
  const bar = page.locator("[data-block-bar='t_enonce']");
  await expect(bar.locator("[data-block-action]")).toHaveCount(3);
  await page.screenshot({ path: "e2e/captures/fil-barre-bloc.png" });
  await bar.locator("[data-block-action='exemple']").click();
  await expect.poll(async () => (await calls(page)).find((c) => c.kind === "bloc")).toMatchObject({ block: "t_enonce", action: "exemple" });
  const after = String((await calls(page)).find((c) => c.kind === "bloc")?.after);
  await expect(frame(page)).toHaveAttribute("data-step", "q1", { timeout: 60_000 });
  // S13m, A2: in an answer zone of its own beside the notebook (its title written). At this
  // speed the answer may already be over (the camera back on the notebook): the zone stays
  await expect(frame(page).locator(":scope > svg.board g[data-annex='q1'][data-zone='1']")).toHaveCount(1, { timeout: 30_000 });
  await expect(frame(page).locator(":scope > svg.board [data-annex-title='Montre un exemple']")).toHaveCount(1);
  await page.waitForTimeout(900); // the title written (fade)
  await page.screenshot({ path: "e2e/captures/s13m-annexe.png" });
  await release(page);
  const next = raw.steps[raw.steps.findIndex((st) => st.id === after) + 1].id;
  await expect(frame(page)).toHaveAttribute("data-step", next, { timeout: 60_000 });
});

test("no action bar on a block during « À toi »", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(page.getByTestId("answer-bar")).toBeVisible({ timeout: 90_000 });
  // a figure of the notebook (the cone), well visible above the « À toi » box
  const fig = page.locator(".lesson-frame [data-el='rim']");
  const b = (await fig.boundingBox())!;
  await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2 + 40);
  await expect(page.locator("[data-block-frame='scene']")).toHaveCount(1);
  await expect(page.locator("[data-block-action]")).toHaveCount(0);
});

test("« Visualisation… » while the next step is written, then the lesson goes on", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, holdAfter: "s1" });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "loading", { timeout: 60_000 });
  await expect(page.getByTestId("visualizing")).toBeVisible();
  await expect(page.getByText("Étape 1 sur 7")).toBeVisible(); // counted on the plan
  await page.screenshot({ path: "e2e/captures/direct-attente.png" });
  await release(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  await expect(page.getByTestId("visualizing")).toHaveCount(0);
});

test("before the first step: the tutor prepares the lesson (place in the queue)", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, wait: 3 });
  await page.goto("/lecon/nouvelle?enonce=cone&vitesse=10");
  await expect(page.getByTestId("live-waiting")).toHaveText(/place 3/, { timeout: 60_000 });
  // C2: no waiting screen: already the paper of the board, the phrase written on it by hand
  await expect(page.getByTestId("board-wait")).toBeVisible();
  await expect(page.getByTestId("board-wait")).toHaveCSS("background-color", "rgb(251, 248, 241)");
  await expect(page.getByTestId("live-waiting")).toHaveCSS("font-family", /Griboard Caveat/);
  await expect(page.locator(".lesson-loading")).toHaveCount(0);
  await release(page);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
});

test("S13e: the board at once, while the plan takes 8 s to be written", async ({ page }) => {
  const raw = await reservoir(page);
  await page.addInitScript(() => {
    const w = window as unknown as { __boardAt?: number };
    const t = setInterval(() => {
      if (!document.querySelector(".lesson-frame")) return;
      w.__boardAt = performance.now();
      clearInterval(t);
    }, 10);
  });
  await fakeFil(page, { raw, planDelay: 8000 });
  // S13ze: the first load of the page compiles it (dev server, cold): it took more than the
  // second measured below. Opened once before the measure, then loaded again
  await page.goto("/lecon/nouvelle?enonce=cone&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 120_000 });
  await page.goto("/lecon/nouvelle?enonce=cone&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  const took = await page.evaluate(() => {
    const w = window as unknown as { __boardAt: number; __filStartAt: number };
    return w.__boardAt - w.__filStartAt;
  });
  expect(took).toBeLessThan(1000);
  await expect(page.getByTestId("live-waiting")).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/fil-demarrage.png" });
  // then the plan comes, and the lesson goes on with it. S13zf: no gesture was made on this
  // page (two `goto`): the lesson starts by its button (it was the cause of the unstable runs:
  // the test passed only when the browser still counted a gesture)
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s1", { timeout: 60_000 });
});

test("S13zf: another tab while the tutor writes: the lesson is not paused; another page: nothing keeps playing", async ({ page }) => {
  // (decision of 08/12: replaces the pause of S13e; the lesson going on while hidden: s13zf.spec.ts)
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await page.goto("/lecon/nouvelle?enonce=cone");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 30_000 });
  const visibility = (state: "hidden" | "visible") =>
    page.evaluate((state) => {
      Object.defineProperty(document, "visibilityState", { value: state, configurable: true });
      document.dispatchEvent(new Event("visibilitychange"));
    }, state);
  await visibility("hidden");
  await page.waitForTimeout(500);
  await expect(frame(page)).not.toHaveAttribute("data-status", "paused");
  await visibility("visible");
  await expect(page.getByTestId("pause-card")).toHaveCount(0);
  // another page: the lesson screen goes away, nothing keeps playing (no error either)
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  await page.goto("/");
  await page.waitForTimeout(300);
  expect(errors).toEqual([]);
});

test("S13ze: a request refused shows the usual card, « Revenir » goes back to the form", async ({ page }) => {
  await fakeFil(page, { raw: await reservoir(page), refused: "Je ne peux pas faire cette leçon. Reformule ta demande : rien n'a été décompté." });
  await page.goto("/lecon/nouvelle?enonce=x");
  const card = page.getByTestId("live-refused");
  await expect(card).toBeVisible({ timeout: 60_000 });
  await expect(card).toContainText("Je ne peux pas faire cette leçon");
  await expect(frame(page)).toHaveCount(0); // nothing of a lesson
  await page.screenshot({ path: "e2e/captures/s13ze-refus.png" });
  await card.getByRole("button", { name: "Revenir" }).click();
  await expect(page.getByTestId("live-form")).toBeVisible({ timeout: 30_000 });
});

test("a lesson that could not be written says so", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, startFails: true });
  await page.goto("/lecon/nouvelle?enonce=x");
  await expect(page.getByTestId("live-error")).toHaveText(/n'a pas réussi/, { timeout: 60_000 });
});

test("a step that could not be written: « Réessayer la suite » asks for it again", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, failAfter: "s1" });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  const card = page.getByTestId("live-stop");
  await expect(card).toBeVisible({ timeout: 120_000 });
  await expect(page.getByTestId("visualizing")).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/nouvelle-arret.png" });
  await card.locator('[data-action="retry-live"]').click();
  await expect(card).toHaveCount(0);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
});

test("S08l: a step that does not come in time stops the lesson with the same card", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, holdAfter: "s1" });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&attente=1500"); // 45 s in real use
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "loading", { timeout: 60_000 });
  const card = page.getByTestId("live-stop");
  await expect(card).toBeVisible({ timeout: 30_000 });
  await card.locator('[data-action="retry-live"]').click();
  await expect(card).toHaveCount(0);
  await release(page); // the step asked again comes
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
});

test("S08l: a preparation that fails while the lesson waits shows the card", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, holdAfter: "s1" });
  // V1: the opening may be prepared again before s2 (the programme written without being read
  // once step 1 is ready): only the preparations asked once the lesson waits for s2 fail
  let armed = false;
  let broken = true;
  await page.route("**/api/scenario/preparer**", async (route) => {
    if (armed && broken) return route.fulfill({ status: 500, json: { detail: "panne" } });
    return route.continue();
  });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "loading", { timeout: 60_000 });
  armed = true;
  await release(page); // s2 comes, its preparation fails
  const card = page.getByTestId("live-stop");
  await expect(card).toBeVisible({ timeout: 60_000 });
  broken = false;
  await card.locator('[data-action="retry-live"]').click();
  await release(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
});

test("R14: a 500 on the welcome voice, then on the layouts: tried again, the lesson goes on", async ({ page }) => {
  const raw = await reservoir(page);
  // the welcome's voice fails three times (the call and its two new tries): said without voice
  await fakeFil(page, { raw, voice: 1, voiceFails: { _debut: 3 } });
  let failing = 4; // the first layout and its two new tries, then the next one: a bare 500
  let layouts = 0;
  await page.route("**/api/scenario/preparer**", async (route) => {
    layouts += 1;
    if (failing-- > 0) return route.fulfill({ status: 500, body: "Internal Server Error" });
    return route.continue();
  });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await expect(page.getByTestId("live-error")).toHaveCount(0);
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  await expect(page.getByTestId("live-error")).toHaveCount(0);
  await expect(page.getByTestId("live-stop")).toHaveCount(0);
  const voiced = await page.evaluate(() => (window as unknown as { __voix?: string[] }).__voix ?? []);
  expect(voiced.filter((v) => v === "_debut").length).toBe(3);
  expect(layouts).toBeGreaterThan(4);
});

// S11c: the voice. The fake server says each beat with 1 s of silence (a real WAV).
const segments = (page: Page) =>
  page.evaluate(() => (window as unknown as { __player: { segments: () => { step: string; kind: string; dur: number }[] } }).__player.segments());

test("S11h: an error of the API at the start is said, never a wait without end", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, startStatus: 500 });
  await page.goto("/lecon/nouvelle?enonce=x");
  const error = page.getByTestId("live-error");
  await expect(error).toContainText("Le tuteur n'a pas pu démarrer la leçon. Réessaie.", { timeout: 60_000 });
  await expect(error.locator('[data-action="retry-start"]')).toBeVisible();
});

test("voice: each beat said lasts its audio and a short pause", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, voice: 1 });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=4");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  expect((await calls(page))[0]).toMatchObject({ kind: "start", voix_active: true });
  await begin(page);
  // audio (1 s) + pause (0.3 s from the fake session); S11f: the last beat of the step ends on
  // 1.2 s more, a beat that writes a lot lasts its writing (14 characters a second at most)
  await expect.poll(async () => {
    const durs = (await segments(page)).filter((s) => s.step === "s1" && s.kind === "beat").map((s) => s.dur);
    return durs.length === raw.steps[0].beats.length && durs.every((d) => d >= 1.299) && durs[durs.length - 1] >= 2.499;
  }).toBe(true);
  // the next step is asked with the setting, and said before it plays
  await expect.poll(async () => (await calls(page)).find((c) => c.kind === "suite"), { timeout: 30_000 }).toMatchObject({ voix_active: true });
  await expect.poll(() => page.evaluate(() => (window as unknown as { __voix?: string[] }).__voix ?? []), { timeout: 30_000 }).toContain("s2");
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
});

test("voice: « Voix » off, nothing is said and the durations stay estimated", async ({ page }) => {
  await page.addInitScript(() => window.localStorage.setItem("griboard.reglages", JSON.stringify({ voice: false, v: 2 })));
  const raw = await reservoir(page);
  await fakeFil(page, { raw, voice: 1 });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  expect((await calls(page))[0]).toMatchObject({ kind: "start", voix_active: false });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  expect(await page.evaluate(() => (window as unknown as { __voix?: string[] }).__voix)).toBeUndefined();
  const durs = (await segments(page)).filter((s) => s.step === "s1" && s.kind === "beat").map((s) => s.dur);
  expect(durs.some((d) => Math.abs(d - 1.3) > 0.01)).toBe(true);
});

test("S11g: a page loaded again takes up the lesson where it was, nothing written again", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, state: 3 });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await expect(page).toHaveURL(/session=t1/);
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  await page.reload();
  await expect(page.locator('[data-action="resume-lesson"]')).toBeVisible({ timeout: 60_000 });
  const urls = await page.evaluate(() => (window as unknown as { __fil: { url: string }[] }).__fil.map((c) => c.url));
  expect(urls.some((u) => u.endsWith("/api/generation/fil"))).toBe(false); // never a new lesson
  expect(urls.some((u) => u.endsWith("/api/generation/fil/t1"))).toBe(true);
  await page.locator('[data-action="resume-lesson"]').click();
  await expect(frame(page)).toHaveAttribute("data-step", "s2");
});

test("S11g: a lesson gone says so, and nothing starts by itself", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, { raw, gone: true });
  await page.goto("/lecon/nouvelle?enonce=x&session=t1");
  await expect(page.getByTestId("live-error")).toContainText("expiré", { timeout: 60_000 });
  const urls = await page.evaluate(() => (window as unknown as { __fil: { url: string }[] }).__fil.map((c) => c.url));
  expect(urls.some((u) => u.endsWith("/api/generation/fil"))).toBe(false);
});
