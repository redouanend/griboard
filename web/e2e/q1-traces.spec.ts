// Q1: the trace of each oral intervention is sent at its end (POST …/intervention/trace): what
// was heard (final, provisional), the board before and after, what the tutor said, the times.
// Then /dev/traces lists them with their stages. Lesson « au fil » simulated (`fil-fake`), the
// recognition simulated (`mic-fake`): nothing paid. Run alone: `npx playwright test e2e/q1-traces.spec.ts`.
import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir } from "./fil-fake";
import { fakeMic, speak } from "./mic-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
type Trace = { tour?: number; transcription?: string; provisoire?: string; ordre?: string; annonce?: string; avant?: { ids: string[]; etape: string }; apres?: { ids: string[] }; temps?: Record<string, number> };
// the calls logged by the fake server, with their url (`calls` keeps only the body)
const traces = (page: Page) =>
  page.evaluate(() => (window as unknown as { __fil: { url: string; body: unknown }[] }).__fil.filter((c) => c.url.endsWith("/intervention/trace")).map((c) => c.body)) as Promise<Trace[]>;

// the microphone allowed (fake device), as in s13u: the lesson's voice watch listens
test.use({
  viewport: { width: 1280, height: 720 },
  permissions: ["microphone"],
  launchOptions: {
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${path.resolve(__dirname, "fixtures", "voix-simulee.wav")}`],
  },
});

test("Q1: an order said leaves a trace with the board before and after", async ({ page }) => {
  await fakeMic(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, hand: "Parce que le cône s'élargit." });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose&dev=1");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", /s\d/, { timeout: 60_000 });
  await page.waitForTimeout(3_000); // something written on the board
  await speak(page, ["efface", "le", "tableau"]);
  await expect(page.getByTestId("act-note")).toHaveText("Tableau effacé", { timeout: 10_000 });
  await expect.poll(async () => (await traces(page)).length, { timeout: 15_000 }).toBe(1);
  const [t] = await traces(page);
  expect(t.ordre).toBe("effacer_tableau");
  expect(t.transcription?.toLowerCase()).toContain("efface le tableau");
  expect(t.provisoire?.toLowerCase()).toContain("efface le");
  expect(t.annonce).toBeTruthy();
  expect(t.avant?.ids.length).toBeGreaterThan(0);
  expect(t.apres?.ids.filter((i) => t.avant?.ids.includes(i))).toEqual([]);
  expect(typeof t.tour).toBe("number");
  expect(t.temps?.texte_final).toBeGreaterThanOrEqual(0);
});

test("Q1: /dev/traces shows each trace and its stages", async ({ page }) => {
  await page.route("**/api/generation/fil/abc/traces", (route) =>
    route.fulfill({
      json: {
        id: "abc",
        nombre: 2,
        rates: { entendre: 1, comprendre: 0, executer: 1, annoncer: 0 },
        signaux: {},
        traces: [
          { tour: 1, chemin: "direct", ordre: "effacer_tableau", transcription: "efface le tableau", nettoye: "efface le tableau", provisoire: "efface le", echo: false, annonce: "C'est effacé.", avant: { ids: ["a"], etape: "s1", temps: 2 }, apres: { ids: ["a"], etape: "s1", temps: 3 }, temps: { texte_final: 0, reprise: 1200 }, decision: { ordre: "effacer_tableau" }, controles: [], categories: { executer: "effacer tout : 1 élément(s) encore visible(s) (a)" }, signaux: [] },
          { tour: 2, chemin: "", ordre: "", transcription: "la tangente", nettoye: "la tangente", provisoire: "", echo: true, annonce: "", avant: null, apres: null, temps: {}, decision: {}, controles: [], categories: { entendre: "écho filtré" }, signaux: [] },
        ],
      },
    }),
  );
  await page.goto("/dev/traces?id=abc");
  await expect(page.getByTestId("trace")).toHaveCount(2);
  await expect(page.getByTestId("summary")).toContainText("Entendre 1");
  await expect(page.getByTestId("stages").first()).toContainText("Exécuter");
  await expect(page.getByTestId("stages").nth(1)).toContainText("Entendre");
});
