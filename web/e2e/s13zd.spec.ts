import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir } from "./fil-fake";
import { barge, fakeMic, say } from "./mic-fake";

// S13zd (trial of 08/12): while « À toi » waits and the tutor and Gribou are silent, one word or
// a number is the answer, sent as it is (« 20 » was ignored: the recognition opened on a voice
// heard and missed it). The recognition is simulated (`__say`), as in s13y.spec.ts.
test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${path.resolve(__dirname, "fixtures", "voix-simulee.wav")}`],
  },
});

const frame = (page: Page) => page.locator(".lesson-frame");
const answers = async (page: Page) => (await calls(page)).filter((c) => c.kind === "reponse").map((c) => String(c.text));

test("« À toi »: « 20 » said in the silence is the answer, sent as it is", async ({ page }) => {
  await fakeMic(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, verdicts: [{ verdict: "juste", by: "modele", missing: "", relance: "Bien vu !" }] });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
  // Gribou asked its question; then nothing of the application plays for 1.5 s
  // D3: written (no sound here), it stays in the bubble until the answer: the time it is read
  await expect(page.getByTestId("gribou-subtitle")).toBeVisible({ timeout: 15_000 });
  await page.waitForTimeout(4500);
  await page.waitForTimeout(1800);
  expect(await answers(page)).toEqual([]);
  // the recognition already listens (no voice had to be detected first): one word is enough
  await say(page, "20");
  await expect(page.getByTestId("verdict")).toHaveText("Bien vu !", { timeout: 10_000 });
  expect(await answers(page)).toEqual(["20"]);
  expect(await barge(page)).toContain("answer");
  expect(await barge(page)).not.toContain("cut");
});
