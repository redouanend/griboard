// V3 (« parler d'abord, agir ensuite », INTERVENTION_MODE=parole): the browser reads the stream
// of POST …/intervention/parole. The first sentence is said as soon as it comes (before `fin`),
// each sentence shown as it is said; a going back is done after the speech, announced by the
// cached `fait` phrase; a « X ou Y ? » waits for the answer with its 2 quick answers, and a
// sentence after the question is never said; a mini-step stops the speech.
// Lesson « au fil » simulated (`fil-fake`, session told `intervention: "parole"`): nothing paid.
// Run alone: `npx playwright test e2e/v3-parole.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Ev, type Fake } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const bar = (page: Page) => page.getByTestId("answer-bar");
const TUTOR = { id: "lea", name: "Léa", gender: "f", color: "#B4497A", relances: { bonne: 4, presque: 3, erreur: 4, accueil: 4, fait_retour: 3, fait_ecrire: 3 } };

test.use({ viewport: { width: 1280, height: 720 } });

type Mark = { at: number; what: string; value: string };

/** Records, in order: each step played, each text of the answer's line, each sound played. */
async function watch(page: Page) {
  await page.addInitScript(() => {
    const w = window as unknown as { __marks: { at: number; what: string; value: string }[] };
    w.__marks = [];
    const mark = (what: string, value: string) => w.__marks.push({ at: performance.now(), what, value });
    const play = HTMLMediaElement.prototype.play;
    HTMLMediaElement.prototype.play = function () {
      const hash = this.src.split("#")[1] ?? "";
      if (hash) mark("son", decodeURIComponent(hash));
      return play.call(this);
    };
    let step = "";
    let line = "";
    const look = () => {
      const s = document.querySelector(".lesson-frame")?.getAttribute("data-step") ?? "";
      if (s !== step) mark("etape", (step = s));
      const t = document.querySelector('[data-testid="hand-reply"]')?.textContent?.replace(/\s+/g, " ").trim() ?? "";
      if (t !== line) {
        line = t;
        if (t) mark("ligne", t);
      }
    };
    new MutationObserver(look).observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
  });
}

const fin = (more: Ev): Ev => ({
  type: "fin",
  chemin: "parole",
  forme: "orale",
  suite: "garder",
  exchanges: 1,
  max: 30,
  voice: null,
  decision: { intentions: ["question_cours"], reponse: "repondre", pedagogie: "directe", reprise: "auto", actions: [] },
  reparations: [],
  solution: false,
  silence: false,
  fait: null,
  ...more,
});

async function open(page: Page, parole: Fake["parole"], extra: Partial<Fake> = {}) {
  await watch(page);
  const raw = await reservoir(page);
  await fakeFil(page, { raw, tutor: TUTOR, voice: 1, session: { intervention: "parole" }, parole, ...extra });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
}

async function ask(page: Page, text: string): Promise<number> {
  const t0 = await page.evaluate(() => performance.now());
  await page.keyboard.press("c");
  await bar(page).getByLabel("Ta question").fill(text);
  await bar(page).getByRole("button", { name: "Envoyer" }).click();
  return t0;
}

const marksFrom = async (page: Page, t0: number) =>
  (await page.evaluate(() => (window as unknown as { __marks: Mark[] }).__marks)).filter((m) => m.at >= t0).map((m) => ({ ...m, at: Math.round(m.at - t0) }));
const finAt = async (page: Page, t0: number) =>
  Math.round(((await page.evaluate(() => (window as unknown as { __parole: { at: number; type: string }[] }).__parole)).find((m) => m.type === "fin")?.at ?? 0) - t0);

test("V3: the first sentence said before the end of the stream; the going back done after the speech, announced by `fait`", async ({ page }) => {
  const first = "La pente, c'est la montée de la courbe.";
  const second = "Plus elle monte vite, plus la dérivée est grande.";
  await open(page, [[
    { at: 150, line: { type: "phrase", text: first, index: 0 }, sound: 1.2 },
    { at: 250, line: { type: "actions", tableau: [], ecrire: null, refus: false } },
    { at: 400, line: { type: "phrase", text: second, index: 1 }, sound: 1 },
    { at: 2600, line: fin({ dit: `${first} ${second}`, revenir: "s1", fait: { cle: "fait_retour.0", text: "On revient à cette étape." } }), sound: 0.6 },
  ]], { holdAfter: "s2" });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  const t0 = await ask(page, "pourquoi la pente ?");
  await expect.poll(async () => (await marksFrom(page, t0)).some((m) => m.what === "etape" && m.value === "s1"), { timeout: 30_000 }).toBe(true);
  const marks = await marksFrom(page, t0);
  const log = JSON.stringify(marks);
  const end = await finAt(page, t0);
  const sound1 = marks.find((m) => m.what === "son" && m.value.startsWith("La pente"));
  const sound2 = marks.find((m) => m.what === "son" && m.value.startsWith("Plus elle"));
  const fait = marks.find((m) => m.what === "son" && m.value === "fait");
  const back = marks.find((m) => m.what === "etape" && m.value === "s1");
  expect(sound1, log).toBeTruthy();
  expect(sound1!.at, log).toBeLessThan(end); // the first sound before `fin`
  expect(marks.some((m) => m.what === "ligne" && m.value === first), log).toBe(true); // shown as it is said
  expect(sound2!.at, log).toBeGreaterThan(sound1!.at + 1000); // after the first one, never over it
  expect(fait!.at, log).toBeGreaterThan(sound2!.at); // the action done announced after the speech
  expect(back!.at, log).toBeGreaterThan(fait!.at); // then carried out
  expect((await calls(page)).filter((c) => c.kind === "intervention").map((c) => c.url ?? c.text)).toHaveLength(1);
});

test("V3: a « X ou Y ? » waits for the answer with its 2 quick answers; a sentence after it is never said", async ({ page }) => {
  const choice = "Tu veux dire la dérivée seconde, ou la dérivée en un point ?";
  const after = "Là, on est sur la dérivée en un point.";
  await open(page, [[
    { at: 150, line: { type: "phrase", text: choice, index: 0 }, sound: 1 },
    { at: 250, line: { type: "phrase", text: after, index: 1 }, sound: 1 },
    { at: 400, line: { type: "actions", tableau: [], ecrire: null, refus: false } },
    { at: 700, line: fin({ dit: choice, decision: { intentions: ["question_cours"], reponse: "preciser", pedagogie: "directe", reprise: "attendre", actions: [] }, reponses_rapides: ["La dérivée seconde", "La dérivée en un point"] }) },
  ]], { holdAfter: "s2" });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  const t0 = await ask(page, "explique-moi la dérivée double");
  const quick = bar(page).getByTestId("quick-answers");
  await expect(quick.locator("button")).toHaveText(["La dérivée seconde", "La dérivée en un point", "Je ne sais pas"], { timeout: 20_000 });
  await page.waitForTimeout(2500);
  await expect(frame(page)).not.toHaveAttribute("data-status", "playing"); // the lesson waits
  await expect(quick).toBeVisible();
  const marks = await marksFrom(page, t0);
  const log = JSON.stringify(marks);
  expect(marks.some((m) => m.what === "son" && m.value.startsWith("Tu veux dire")), log).toBe(true);
  expect(marks.some((m) => m.value.includes("Là, on est")), log).toBe(false); // never said nor shown
  await page.screenshot({ path: "e2e/captures/v3-choix.png" });
});

test("V3: a mini-step stops the speech; `fait_ecrire` said instead of the cached « tableau »", async ({ page }) => {
  const first = "Je vois, c'est la pente qui te gêne.";
  const cut = "Cette phrase ne doit jamais être dite.";
  await open(page, [[
    { at: 150, line: { type: "phrase", text: first, index: 0 }, sound: 1 },
    { at: 300, line: { type: "actions", tableau: [], ecrire: { quoi: "La pente", type: "explication" }, refus: false } },
    { at: 450, line: { type: "phrase", text: cut, index: 1 }, sound: 1 },
    { at: 900, line: fin({ dit: first, forme: "tableau", fait: { cle: "fait_ecrire.0", text: "Je te l'écris au tableau." } }), sound: 0.5 },
  ]], { holdAfter: "s2" });
  await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 60_000 });
  const t0 = await ask(page, "j'ai pas compris la pente");
  await expect.poll(async () => (await calls(page)).some((c) => c.kind === "etape"), { timeout: 30_000 }).toBe(true);
  await page.waitForTimeout(1500);
  const marks = await marksFrom(page, t0);
  const log = JSON.stringify(marks);
  const said = marks.find((m) => m.what === "son" && m.value.startsWith("Je vois"));
  const fait = marks.find((m) => m.what === "son" && m.value === "fait");
  expect(said, log).toBeTruthy();
  expect(fait, log).toBeTruthy();
  expect(fait!.at, log).toBeGreaterThan(said!.at);
  expect(marks.some((m) => m.value.includes("jamais être dite")), log).toBe(false);
});
