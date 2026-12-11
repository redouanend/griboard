// B3: « Mon examen » becomes a course (« Un cours »). A course sent from the home page gives a
// plan in chapters (simulated short call: two chapters), the progress drawn, the next notion on
// the post-it; the plan changed in place (rename, move, remove, add by a sentence) and kept on
// the API (read again: the same, no new call); a notion « En cours » then « Vue »: « Reprendre »,
// the progress, the small exercise (the 1st question of its recap, mocked: no model); the home
// page and « Mes tableaux » show the course first. No model, no voice.
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";

test.use({ viewport: { width: 1280, height: 900 } });

const COURSE = ["Bagging", "Bootstrap samples, one model per sample.", "", "Random forests", "Trees on random features.", "", "Boosting", "Models fitted one after the other."].join("\n");

const RECAP = {
  titre: "Bagging",
  recap: {
    essentiel: ["Un", "Deux", "Trois", "Quatre"],
    quiz: [
      { question: "Que moyenne le bagging ?", choix: ["Des modèles", "Des pages", "Des notes", "Rien"], bonne: 0, explication: "Il moyenne des modèles appris sur des tirages." },
      { question: "Q2", choix: ["a", "b", "c", "d"], bonne: 1, explication: "e" },
      { question: "Q3", choix: ["a", "b", "c", "d"], bonne: 2, explication: "e" },
    ],
    cartes: [1, 2, 3, 4, 5].map((i) => ({ recto: `r${i}`, verso: `v${i}` })),
  },
  nouveau: true,
};

async function newCourse(page: Page, made: string[]) {
  page.on("request", (r) => {
    if (r.method() === "POST" && /\/api\/examen$/.test(r.url())) made.push(r.postData() ?? "");
  });
  await page.goto("/");
  await page.locator('[data-action="file-pick"]').setInputFiles({ name: "cm3.txt", mimeType: "text/plain", buffer: Buffer.from(COURSE) });
  await page.locator(".home-bubble[data-mode=\"exam\"]").click();
  await expect(page.locator(".home-bubble[data-mode=\"exam\"]")).toHaveText("Un cours");
  await page.locator('[data-action="home-start"]').click();
  await expect(page).toHaveURL(/\/examen\?id=x/, { timeout: 30_000 });
  await expect(page.getByTestId("space-chapter")).toHaveCount(2);
}

async function post(page: Page, path: string, data: unknown) {
  const csrf = (await page.context().cookies()).find((c) => c.name === "gb_csrf")?.value ?? "";
  const res = await page.request.post(`/api${path}`, { data, headers: { "X-CSRF-Token": csrf } });
  expect(res.ok()).toBe(true);
}

test("B3: a course in chapters, its plan changed and kept", async ({ page }) => {
  await signIn(page);
  const made: string[] = [];
  await newCourse(page, made);
  const chapters = page.getByTestId("space-chapter");
  await expect(chapters.locator("h2")).toHaveText(["Moyenner des modèles", "Corriger pas à pas"]);
  await expect(chapters.nth(0).getByTestId("exam-notion")).toHaveText([/Bagging/, /Forêts aléatoires/]);
  await expect(chapters.nth(1).getByTestId("chapter-progress")).toHaveText("0 sur 1 vues");
  await expect(page.getByTestId("space-progress")).toContainText("0 sur 3 vues");
  await expect(page.getByTestId("space-next")).toContainText("À voir ensuite");
  await expect(page.getByTestId("space-next")).toContainText("Bagging");
  await page.screenshot({ path: "e2e/captures/b3-cours.png" });

  // the plan changed in place (no model)
  await page.getByTestId("plan-edit").click();
  const rows = page.getByTestId("notion-edit");
  await expect(rows).toHaveCount(3);
  const first = rows.nth(0).locator('[data-action="rename"]');
  await first.fill("Le bagging");
  await first.press("Enter");
  await expect(rows.nth(0).locator('[data-action="rename"]')).toHaveValue("Le bagging");
  // Boosting up: past the top of its chapter, at the end of the one before
  await rows.nth(2).locator('[data-action="notion-up"]').click();
  await expect(chapters.nth(1).getByTestId("notion-edit")).toHaveCount(0);
  await expect(chapters.nth(0).getByTestId("notion-edit")).toHaveCount(3);
  await chapters.nth(0).getByTestId("notion-edit").nth(1).locator('[data-action="notion-remove"]').click();
  await expect(rows).toHaveCount(2);
  await chapters.nth(1).getByTestId("notion-add-text").fill("il manque la validation croisée");
  await chapters.nth(1).locator('[data-action="notion-add"]').click();
  await expect(chapters.nth(1).getByTestId("notion-edit").locator('[data-action="rename"]')).toHaveValue("La validation croisée");
  await page.screenshot({ path: "e2e/captures/b3-plan-modifie.png" });
  await page.getByTestId("plan-edit").click();

  // read again: kept on the API, no new call
  await page.reload();
  await expect(page.getByTestId("exam-notion")).toHaveText([/Le bagging/, /Boosting/, /La validation croisée/]);
  expect(made).toHaveLength(1);

  // the home page: « Un cours » proposes to take it up; « Mes tableaux »: the course first
  await page.goto("/");
  await page.locator(".home-bubble[data-mode=\"exam\"]").click();
  await expect(page.getByTestId("home-courses")).toContainText("Arbres de décision et méthodes d'ensemble");
  await page.goto("/tableaux");
  await expect(page.locator(".boards-card").first()).toContainText("Mon cours : Arbres de décision");
});

test("B3: progress, « Reprendre », the next notion and the small exercise", async ({ page }) => {
  await signIn(page);
  await page.route("**/api/fin/**/recap", (route) => route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify(RECAP) }));
  await newCourse(page, []);
  const id = new URL(page.url()).searchParams.get("id") ?? "";
  const ids = await page.getByTestId("exam-notion").evaluateAll((all) => all.map((b) => b.getAttribute("data-notion") ?? ""));
  // the first notion's board opened (« En cours »)
  await post(page, `/examen/${id}/etat`, { notion: ids[0], etat: "e", session: "lecon1" });
  await page.reload();
  const first = page.getByTestId("exam-notion").first();
  await expect(first).toHaveAttribute("data-state", "e");
  await expect(first.getByTestId("exam-resume")).toHaveText("Reprendre");
  await expect(page.getByTestId("space-next")).toContainText("On reprend");
  await expect(page.locator('[data-action="space-next"]')).toHaveText("Reprendre");
  await expect(page.getByTestId("space-exercise")).toHaveCount(0);
  // finished (« Vue »): the progress, the next notion, the small exercise
  await post(page, `/examen/${id}/etat`, { notion: ids[0], etat: "v", session: "lecon1" });
  await page.reload();
  await expect(first).toHaveAttribute("data-state", "v");
  await expect(page.getByTestId("space-progress")).toContainText("1 sur 3 vues");
  await expect(page.getByTestId("chapter-progress").first()).toHaveText("1 sur 2 vues");
  await expect(page.getByTestId("space-next")).toContainText("Forêts aléatoires");
  const exercise = page.getByTestId("space-exercise");
  await expect(exercise).toContainText("Que moyenne le bagging ?");
  await exercise.locator('[data-choice="0"]').click();
  await expect(page.getByTestId("exercise-said")).toContainText("Bien vu !");
  await page.screenshot({ path: "e2e/captures/b3-exercice.png" });
  await page.locator('[data-action="exercise-done"]').click();
  await expect(exercise).toHaveCount(0);
  await page.reload();
  await expect(page.getByTestId("space-progress")).toContainText("1 sur 3 vues");
  await expect(page.getByTestId("space-exercise")).toHaveCount(0); // proposed once
  // the next notion opens its board
  await page.locator('[data-action="space-next"]').click();
  await expect(page).toHaveURL(new RegExp(`/lecon/nouvelle\\?.*rang=${ids[1]}`));
});
