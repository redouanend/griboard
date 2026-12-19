// AG1 (the tutor-agent, TUTEUR_AGENT): the session says `intervention: "agent"`; a message of
// the student goes to POST …/agent (never …/intervention/*); its sentences are said as they
// come, its tools carried out (the board acts at the end of the sentence, a new programme with
// the step being played cut at once, then the first new step).
// Lesson « au fil » simulated (`fil-fake`): nothing paid. Run alone:
// `npx playwright test e2e/agent-socle.spec.ts`.
import { expect, test, type Page } from "@playwright/test";

import { begin, calls, fakeFil, reservoir, type Ev, type Step } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const bar = (page: Page) => page.getByTestId("answer-bar");

test.use({ viewport: { width: 1280, height: 720 } });

const NEW: Step[] = [
  {
    id: "s8",
    kind: "explain",
    beats: [
      { say: "Je barre ce qui ne sert plus et j'écris la nouvelle suite du programme.", do: [{ do: "draw", el: { type: "list", id: "g_prog2", ordered: true, aside: true, items: ["Le sens de la division", "Poser une division"] } }] },
      { say: "Diviser, c'est partager en parts égales.", do: [{ do: "section", title: "Le sens de la division" }, { do: "draw", el: { type: "text", id: "s8_t", text: "Diviser = partager." } }] },
    ],
  } as unknown as Step,
  { id: "s9", kind: "explain", beats: [{ say: "On pose la division.", do: [{ do: "section", title: "Poser une division" }, { do: "draw", el: { type: "text", id: "s9_t", text: "84 ÷ 4" } }] }] } as unknown as Step,
];
const NEW_PLAN = [
  { id: "s8", title: "Le sens de la division", kind: "explain", dur: 20 },
  { id: "s9", title: "Poser une division", kind: "explain", dur: 20 },
];

const urlsOf = (page: Page) => page.evaluate(() => (window as unknown as { __fil: { url: string }[] }).__fil.map((c) => c.url));

const fin = (more: Ev): Ev => ({
  type: "fin",
  chemin: "agent",
  forme: "orale",
  suite: "garder",
  exchanges: 1,
  max: 30,
  voice: null,
  decision: { intentions: [], reponse: "repondre", reprise: "auto", actions: [] },
  actions_tableau: [],
  fait: null,
  solution: false,
  silence: false,
  ...more,
});

test("AG1: « passe à la division » → the sentence said, the programme rewritten, the step cut, the new step played", async ({ page }) => {
  const errors: string[] = [];
  page.on("pageerror", (e) => errors.push(e.message));
  const said = "D'accord, on laisse ça et on passe à la division.";
  const raw = await reservoir(page);
  await fakeFil(page, {
    raw,
    voice: 1,
    session: { intervention: "agent" },
    replan: { plan: NEW_PLAN, steps: NEW, titre: "La division", cut: true },
    agent: [[
      { at: 150, line: { type: "phrase", text: said, index: 0 }, sound: 1 },
      { at: 250, line: { type: "outil", nom: "programme_refaire", args: { titre: "La division" }, effet: { plan: true } } },
      { at: 400, line: fin({ dit: said, plan: "replan", decision: { intentions: [], reponse: "repondre", reprise: "replanifier", actions: [] } }) },
    ]],
  });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", /s\d/, { timeout: 60_000 });
  await page.keyboard.press("c");
  await bar(page).getByLabel("Ta question").fill("c'est bon passe à la division");
  await bar(page).getByRole("button", { name: "Envoyer" }).click();
  // the sentence of the agent is shown as it is said
  await expect(page.getByTestId("hand-reply")).toContainText("on passe à la division", { timeout: 20_000 });
  // the new programme: its first step is played (the step being played was cut)
  await expect(frame(page)).toHaveAttribute("data-step", "s8", { timeout: 60_000 });
  const log = await calls(page);
  const asked = log.filter((c) => c.kind === "intervention");
  expect(asked).toHaveLength(1);
  expect(asked[0].text).toBe("c'est bon passe à la division");
  const urls = await urlsOf(page);
  expect(urls.filter((u) => u.endsWith("/agent"))).toHaveLength(1);
  expect(urls.some((u) => /\/intervention(\/flux|\/parole)?$/.test(u))).toBe(false);
  expect(errors).toEqual([]);
});

test("AG1: a tool's board act is carried out at the end of the sentence before it", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeFil(page, {
    raw,
    session: { intervention: "agent" },
    agent: [[
      { at: 100, line: { type: "phrase", text: "D'accord, j'efface le tableau.", index: 0 } },
      { at: 200, line: { type: "outil", nom: "effacer", args: { tout: true }, effet: { tableau: [{ nom: "effacer_tout" }] } } },
      { at: 300, line: fin({ dit: "D'accord, j'efface le tableau.", actions_tableau: [{ nom: "effacer_tout" }], decision: { intentions: [], reponse: "repondre", reprise: "hold", actions: ["pause"] } }) },
    ]],
  });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(frame(page)).toHaveAttribute("data-step", /s\d/, { timeout: 60_000 });
  const others = () => page.locator(".lesson-frame > svg.board [data-el]:not([data-el^='g_prog']):visible").count();
  await expect.poll(others, { timeout: 30_000 }).toBeGreaterThan(0);
  const before = await others();
  await page.keyboard.press("c");
  await bar(page).getByLabel("Ta question").fill("je vois plus rien, il y a trop de choses écrites");
  await bar(page).getByRole("button", { name: "Envoyer" }).click();
  // the board emptied by the tool (its note « C'est effacé. » follows the sentence said)
  await expect.poll(others, { timeout: 20_000 }).toBeLessThan(before); // the programme stays
  expect((await urlsOf(page)).filter((u) => u.endsWith("/agent"))).toHaveLength(1);
});
