// E1: the page « Mon examen ». Without a course: one call to POST /examen (simulated model)
// shows the notions of the chapter and the mock exam; the page is a board of « Mes tableaux »
// (filter « Examens »); a notion opened starts its board (POST /generation/fil with
// `examen`), « ← Mon examen » goes back: the notion is « En cours » (V1: « Vue » once its board
// is finished). Fake fil: no model, no voice.
import { expect, test } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir } from "./fil-fake";

test.use({ viewport: { width: 1280, height: 800 } });

test("E1: the page of the notions, a notion opened then back: in progress", async ({ page }) => {
  await signIn(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw });
  const made: string[] = [];
  page.on("request", (r) => {
    if (r.method() === "POST" && /\/api\/examen$/.test(r.url())) made.push(r.postData() ?? "");
  });
  await page.goto("/examen?demande=" + encodeURIComponent("mon examen de maths sur les dérivées"));
  const notions = page.getByTestId("exam-notion");
  await expect(notions).toHaveCount(5, { timeout: 30_000 });
  await expect(page.getByTestId("exam-title")).toHaveText("Maths sur les dérivées");
  await expect(notions.first()).toContainText("Nombre dérivé");
  await expect(notions.first()).toContainText("À voir");
  await expect(page.getByTestId("exam-mock")).toContainText("Examen blanc au tableau");
  await expect(page).toHaveURL(/\/examen\?id=x[0-9a-f]+$/);
  expect(made).toHaveLength(1); // one short call, once
  const examUrl = page.url();
  await page.screenshot({ path: "e2e/captures/e1-mon-examen.png" });

  // « Mes tableaux »: the page is a board, under « Cours » (B3), shown first
  await page.goto("/tableaux");
  await page.locator('[data-action="mode-filter"]').click();
  await page.locator('[data-mode-filter="exam"]').click();
  const card = page.locator(".boards-card", { hasText: "Mon cours : Maths sur les dérivées" });
  await expect(card).toHaveCount(1);
  await card.click();
  await expect(page).toHaveURL(examUrl);
  expect(made).toHaveLength(1); // opened again: no call

  // a notion opened: its board starts, the page's notion in the request
  await page.getByTestId("exam-notion").nth(1).click();
  await expect(page).toHaveURL(/\/lecon\/nouvelle\?.*examen=x/);
  await begin(page);
  const body = await page.evaluate(() => (window as unknown as { __fil: { url: string; body: Record<string, unknown> }[] }).__fil.find((c) => c.url.endsWith("/api/generation/fil"))?.body);
  expect(body).toMatchObject({ statement: "Fonction dérivée", mode: "notion", examen: "notion", sujet: "Maths sur les dérivées" });
  const back = page.locator('[data-action="exam-return"]');
  await expect(back).toBeVisible();
  await back.click();
  await expect(page).toHaveURL(examUrl);
  const second = page.getByTestId("exam-notion").nth(1);
  // V1: back before the end of its board: « En cours », with « Reprendre » (« Vue » once finished)
  await expect(second).toHaveAttribute("data-state", "e");
  await expect(second).toContainText("En cours");
  await expect(second.getByTestId("exam-resume")).toHaveText("Reprendre");
  await expect(page.getByTestId("exam-notion").first()).toHaveAttribute("data-state", "-");
  await expect(page.getByTestId("exam-count")).toContainText("0 sur 5 notions vues");
  expect(made).toHaveLength(1);
  await page.screenshot({ path: "e2e/captures/e1-notion-en-cours.png" });
});

test("E1: « Un cours » (ex « Un examen ») with a course: the page of its notions, nothing read", async ({ page }) => {
  await signIn(page);
  await page.goto("/");
  const course = ["Bagging", "Bootstrap samples, one model per sample.", "", "Random forests", "Trees on random features.", "", "Boosting", "Models fitted one after the other."].join("\n");
  await page.locator('[data-action="file-pick"]').setInputFiles({ name: "cours.txt", mimeType: "text/plain", buffer: Buffer.from(course) });
  await page.locator("#home-ask").fill("mon partiel de machine learning");
  await expect(page.locator('.home-bubble[data-mode="exam"]')).toHaveAttribute("aria-pressed", "true");
  await page.locator('[data-action="home-start"]').click();
  await expect(page).toHaveURL(/\/examen\?id=x/, { timeout: 30_000 });
  // E2: the course's name and its notions in French, named by the (simulated) short call
  await expect(page.getByTestId("exam-title")).toHaveText("Arbres de décision et méthodes d'ensemble");
  await expect(page.getByTestId("exam-notion")).toHaveText([/Bagging/, /Forêts aléatoires \(random forests\)/, /Boosting/]);
  await expect(page.getByTestId("exam-gone")).toHaveCount(0); // the course is still there
});
