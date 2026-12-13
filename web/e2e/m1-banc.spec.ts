// M1: /dev/banc lists the folders of the content bench (the API's answer simulated here: the
// files are on the PC) and replays a lesson with the normal player, without voice nor call to
// the model: the lesson is the hand-made cone (`cone-cahier`), served as a bench lesson.
// Run alone: `npx playwright test e2e/m1-banc.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

const FOLDER = "visuel-haiku-2026-12-13";
const LIST = {
  dossiers: [
    {
      nom: FOLDER,
      lecons: [
        {
          id: "visuel-cone",
          statut: "valide",
          modele: "haiku",
          visuel: { figures: 2, animated_figures: ["cone", "graphe"], linked_curves: ["h_curve"], gestures: 5, refusals_about: 1, refusal_kinds: { vars: 1 } },
        },
      ],
    },
  ],
};

/** The bench API simulated; every other call to the API is logged (none may be a voice or a
 * model call). */
async function fakeBench(page: Page): Promise<string[]> {
  const calls: string[] = [];
  page.on("request", (req) => {
    const url = new URL(req.url());
    if (url.pathname.startsWith("/api/")) calls.push(url.pathname);
  });
  await page.route("**/api/scenario/banc", (route) => route.fulfill({ json: LIST }));
  await page.route(`**/api/scenario/banc/${FOLDER}/visuel-cone`, async (route) => {
    const res = await route.fetch({ url: new URL("/api/scenario/exemples/cone-cahier", route.request().url()).toString() });
    await route.fulfill({ response: res });
  });
  return calls;
}

const frame = (page: Page) => page.locator(".lesson-frame");

test("M1: the bench list, a lesson replayed by the player, back to the list", async ({ page }) => {
  const calls = await fakeBench(page);
  await page.goto("/dev/banc");
  await expect(page.getByRole("heading", { name: /Banc de contenu/ })).toBeVisible();
  await expect(page.getByTestId("banc-dossier")).toContainText(FOLDER);
  await expect(page.getByTestId("banc-dossier")).toContainText("2 figures · 2 animées · 1 courbe liée · 5 gestes · 1 refus sur figure animée (vars 1)");
  await page.getByTestId("banc-lecon").click();
  await expect(page).toHaveURL(new RegExp(`dossier=${FOLDER}&lecon=visuel-cone`));
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-layout", "cahier");
  await page.waitForTimeout(1500);
  // only the lesson and its preparation: no voice synthesis, no generation (the list of the
  // tutors, read by the settings, is no call to a provider)
  expect(calls.filter((c) => /voix|generation|tts/.test(c) && c !== "/api/voix/tuteurs")).toEqual([]);
  expect(calls).toContain(`/api/scenario/banc/${FOLDER}/visuel-cone`);
  expect(calls.some((c) => c.startsWith("/api/scenario/preparer"))).toBe(true);
  await page.getByTestId("banc-retour").click();
  await expect(page.getByTestId("banc-lecon")).toBeVisible();
  await expect(page).toHaveURL(/\/dev\/banc$/);
});

test("M1: a lesson opened by its address; a name the API refuses is not asked", async ({ page }) => {
  const calls = await fakeBench(page);
  await page.goto(`/dev/banc?dossier=${FOLDER}&lecon=visuel-cone`);
  await expect(frame(page)).toHaveAttribute("data-layout", "cahier", { timeout: 60_000 });
  await page.goto("/dev/banc?dossier=..%2F..&lecon=visuel-cone");
  await expect(page.getByTestId("banc-lecon")).toBeVisible();
  expect(calls.filter((c) => c.includes(".."))).toEqual([]);
});
