// E2: the page « Mon examen » after the test of 10/12 (feedback 61 to 64). A course sent in
// « Un examen »: the subtitle is the course's name, the notions are in French with the English
// term of the course (simulated short call); the page prepares the text of its notions on the
// API (POST /examen/preparer, no model) as soon as it opens, and again when reopened; a notion
// and the mock exam start their boards with `examen`. Fake fil: no model, no voice.
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir } from "./fil-fake";

test.use({ viewport: { width: 1280, height: 800 } });

const COURSE = [
  "Decision trees",
  "A tree splits the data.",
  "",
  "Bagging",
  "Bootstrap samples, one model per sample.",
  "",
  "Random forests",
  "Trees on random features.",
  "",
  "Boosting",
  "Models fitted one after the other.",
].join("\n");

async function openPage(page: Page, prepared: string[]) {
  page.on("request", (r) => {
    if (r.method() === "POST" && /\/api\/examen\/preparer$/.test(r.url())) prepared.push(r.postData() ?? "");
  });
  await page.goto("/");
  await page.locator('[data-action="file-pick"]').setInputFiles({ name: "cm3.txt", mimeType: "text/plain", buffer: Buffer.from(COURSE) });
  await page.locator("#home-ask").fill("mon partiel de machine learning");
  await expect(page.locator('.home-bubble[data-mode="exam"]')).toHaveAttribute("aria-pressed", "true");
  await page.locator('[data-action="home-start"]').click();
  await expect(page).toHaveURL(/\/examen\?id=x/, { timeout: 30_000 });
}

function filBody(page: Page) {
  return page.evaluate(() => (window as unknown as { __fil: { url: string; body: Record<string, unknown> }[] }).__fil.find((c) => c.url.endsWith("/api/generation/fil"))?.body);
}

test("E2: the course's name, its notions in French, prepared as the page opens", async ({ page }) => {
  await signIn(page);
  const prepared: string[] = [];
  await openPage(page, prepared);
  await expect(page.getByTestId("exam-title")).toHaveText("Arbres de décision et méthodes d'ensemble");
  await expect(page.getByTestId("exam-title")).not.toHaveText("Ce cours");
  const notions = page.getByTestId("exam-notion");
  await expect(notions).toHaveText([/Bagging/, /Forêts aléatoires \(random forests\)/, /Boosting/]);
  await expect(notions).not.toContainText(["Instability"]);
  await expect.poll(() => prepared.length).toBeGreaterThan(0);
  expect(JSON.parse(prepared[0])).toMatchObject({ notions: ["Bagging", "Forêts aléatoires (random forests)", "Boosting"] });
  await expect(page.getByTestId("exam-gone")).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/e2-mon-examen.png" });

  // reopened from « Mes tableaux »: prepared again, still no reading
  const examUrl = page.url();
  await page.goto("/tableaux");
  await page.goto(examUrl);
  await expect(page.getByTestId("exam-notion")).toHaveCount(3);
  await expect.poll(() => prepared.length).toBeGreaterThan(1);
});

test("E2: a notion and the mock exam start their boards", async ({ page }) => {
  await signIn(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  await openPage(page, []);
  await page.getByTestId("exam-notion").nth(1).click();
  await expect(page).toHaveURL(/\/lecon\/nouvelle\?.*examen=x/);
  await begin(page);
  expect(await filBody(page)).toMatchObject({ demande: "Forêts aléatoires (random forests)", mode: "notion", examen: "notion" });
  await page.locator('[data-action="exam-return"]').click();
  await expect(page).toHaveURL(/\/examen\?id=x/);
  await expect(page.getByTestId("exam-mock")).toContainText("3 à 5 questions type examen");
  await page.getByTestId("exam-mock").click();
  await expect(page).toHaveURL(/\/lecon\/nouvelle\?.*rang=blanc/);
  await begin(page);
  expect(await filBody(page)).toMatchObject({ examen: "blanc", notions: ["Bagging", "Forêts aléatoires (random forests)", "Boosting"] });
});
