// Q7 (trial of 13/12, 19 h, point 2): no bare silence. The rest of the lesson late: the tutor
// says « Je prépare la prochaine étape… » (`transition`) at 2 s, a second at 8 s, never more;
// an answer to an intervention late after the acknowledgement: « Je prépare la réponse… »
// (`prepare_reponse`). The lesson « au fil » simulated (`fil-fake`), the tutor's phrases from
// the API (fake voice): nothing paid. Run alone: `npx playwright test e2e/q7-transition.spec.ts`.
import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, release, reservoir } from "./fil-fake";
import { fakeMic, speak } from "./mic-fake";

test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${path.resolve(__dirname, "fixtures", "voix-simulee.wav")}`],
  },
});

const frame = (page: Page) => page.locator(".lesson-frame");
const TUTOR = { id: "ines", name: "Inès", gender: "f", color: "#7a4", relances: { accueil: 4, tableau: 3, accuse_question: 1, accuse_demande: 1, accuse_incompris: 1, transition: 6, prepare_reponse: 6 } };

function asked(page: Page, situation: string): string[] {
  const keys: string[] = [];
  page.on("request", (r) => {
    const m = r.url().match(new RegExp(`/dire/(${situation}\\.\\d)`));
    if (m) keys.push(m[1]);
  });
  return keys;
}

test("Q7: the next step late: one phrase at 2 s, a second at 8 s, never more, then the lesson goes on", async ({ page }) => {
  const keys = asked(page, "transition");
  const raw = await reservoir(page);
  await fakeFil(page, { raw, voice: 1, tutor: TUTOR, holdAfter: "s1" });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10&deroule=expose");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-status", "loading", { timeout: 60_000 });
  await page.waitForTimeout(1_000);
  expect(keys).toHaveLength(0); // not at once
  await expect.poll(() => keys.length, { timeout: 5_000 }).toBe(1);
  await expect.poll(() => keys.length, { timeout: 10_000 }).toBe(2);
  expect(keys[0]).not.toBe(keys[1]); // never the same variant twice in a row
  await page.waitForTimeout(4_000);
  expect(keys).toHaveLength(2); // never a third
  await release(page);
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
});

test("Q7: an answer late after the acknowledgement: « Je prépare la réponse… »", async ({ page }) => {
  const keys = asked(page, "prepare_reponse");
  await fakeMic(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, voice: 1, tutor: TUTOR, handDelay: 7_000, hand: "Parce que le cône s'élargit." });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", /s\d/, { timeout: 60_000 });
  await page.waitForTimeout(1_500);
  await speak(page, ["pourquoi", "le", "cône", "?"]);
  await expect.poll(() => keys.length, { timeout: 15_000 }).toBeGreaterThanOrEqual(1);
});
