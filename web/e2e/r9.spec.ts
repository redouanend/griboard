// R9 (feedback 59): a QCM answered wrong is corrected on the board before the lesson goes on:
// the step after starts with the beat the API writes (the question written again, the right
// answer under it, one sentence said; `e2e/fixtures/r9-correction.json`, checked against the
// API by `test_the_e2e_fixture_is_the_beat_the_api_writes`). The lesson « au fil » is
// simulated in the browser; the steps are prepared by the real API (/scenario/preparer).
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Step } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const correction = JSON.parse(readFileSync(join(__dirname, "fixtures", "r9-correction.json"), "utf-8")) as { say: string };

test.use({ viewport: { width: 1280, height: 720 } });

test("a wrong QCM: the question stays on the board, the right answer written under it", async ({ page }) => {
  const raw = await reservoir(page);
  const s4 = raw.steps.find((s) => s.id === "s4")!;
  const corrected: Step = { ...s4, beats: [correction, ...s4.beats] };
  await fakeFil(page, { raw, rewrite: { s3: corrected } });
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  await expect(frame(page)).toHaveAttribute("data-step", "s3");
  await page.waitForTimeout(1600);
  await page.locator(".lesson-frame [data-choice='0']").click(); // « augmente »: wrong (B)
  await expect(page.locator(".answer-bar .ko")).toBeVisible();
  const last = async () => (await calls(page)).filter((c) => c.kind === "suite" && c.after === "s3").pop();
  await expect.poll(async () => (await last())?.events).toContainEqual({ step: "s3", kind: "reponse", text: "augmente", correct: false });
  // the step after starts with the correction: the question again, the right answer under it
  await expect(frame(page)).toHaveAttribute("data-step", "s4", { timeout: 60_000 });
  const question = frame(page).locator("svg.board [data-el='cq_s3']").first();
  const answer = frame(page).locator("svg.board [data-el='res_s3']").first();
  await expect(question).toBeVisible({ timeout: 30_000 });
  await expect(answer).toBeVisible({ timeout: 30_000 });
  await expect(answer).toContainText("diminue");
  await expect(question).toContainText("vitesse de montée");
  const q = (await question.boundingBox())!;
  const a = (await answer.boundingBox())!;
  expect(a.y).toBeGreaterThan(q.y); // under the question
  // the sentence said with it (the history keeps what was said)
  expect(correction.say).toMatch(/^La bonne réponse, c'était la B\. /);
  await page.screenshot({ path: "e2e/captures/r9-qcm-faux.png" });
  // the question is still there later in the step (never taken away)
  await page.waitForTimeout(1500);
  await expect(question).toBeVisible();
});
