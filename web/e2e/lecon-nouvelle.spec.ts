// Live generation (S08h) on /lecon/nouvelle: the stream of POST /generation/lecon is simulated
// in the browser (no model called): its events come in two batches, the second one when the
// test releases it. The steps received are prepared by the real API (/scenario/preparer?partiel=1).
import { expect, test, type Page } from "@playwright/test";

const API = "http://localhost:8000";
const frame = (page: Page) => page.locator(".lesson-frame");

type Ev = Record<string, unknown>;

/** Replaces fetch("/api/generation/lecon") by a stream: `first` at once, `rest` on release. */
async function fakeStream(page: Page, first: Ev[], rest: Ev[]) {
  await page.addInitScript(
    ({ first, rest }) => {
      const w = window as unknown as Record<string, unknown>;
      const orig = window.fetch.bind(window);
      window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
        if (!url.includes("/api/generation/lecon")) return orig(input, init);
        w.__liveBody = init?.body;
        const enc = new TextEncoder();
        const body = new ReadableStream<Uint8Array>({
          async start(c) {
            const send = (ev: Ev) => c.enqueue(enc.encode(`event: ${ev.type}\ndata: ${JSON.stringify(ev)}\n\n`));
            first.forEach(send);
            await new Promise((r) => (w.__liveRelease = r));
            rest.forEach(send);
            c.close();
          },
        });
        return new Response(body, { status: 200, headers: { "content-type": "text/event-stream" } });
      };
    },
    { first, rest },
  );
}

const release = (page: Page) => page.evaluate(() => (window as unknown as { __liveRelease: () => void }).__liveRelease());

async function reservoir(page: Page) {
  const res = await page.request.get(`${API}/scenario/exemples/reservoir`);
  return (await res.json()) as { header: Ev; steps: { id: string; beats: unknown[] }[] };
}

const steps = (list: { id: string }[]) => list.map((step) => ({ type: "step", step, fixes: 0 }));

test.use({ viewport: { width: 1280, height: 720 } });

test("the lesson plays the steps already written, waits on « Visualisation… », then goes on", async ({ page }) => {
  const raw = await reservoir(page);
  const first = [{ type: "wait", position: 1 }, { type: "header", header: raw.header }, ...steps(raw.steps.slice(0, 2))];
  await fakeStream(page, first, [...steps(raw.steps.slice(2)), { type: "end", status: "valide" }]);
  await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await expect(frame(page)).toHaveAttribute("data-layout", "cahier");
  // the request carries the statement and the default options
  const sent = JSON.parse(String(await page.evaluate(() => (window as unknown as { __liveBody: string }).__liveBody)));
  expect(sent).toEqual({ statement: "Un réservoir conique se remplit…", mode: "exercise", level: "lycée", stops: "explique" });

  await page.locator('[data-action="start"]').click();
  await expect(frame(page)).toHaveAttribute("data-status", "loading", { timeout: 30_000 });
  await expect(page.getByTestId("visualizing")).toBeVisible();
  const lastReady = raw.steps[0].beats.length + raw.steps[1].beats.length - 1;
  expect(Number(await frame(page).getAttribute("data-seg"))).toBe(lastReady);
  await expect(page.getByText("Étape 2 sur 7")).toBeVisible(); // counted on the plan, not the steps received
  await page.screenshot({ path: "e2e/captures/direct-attente.png" });

  await release(page);
  await expect(frame(page)).toHaveAttribute("data-status", /playing|waiting/, { timeout: 30_000 });
  await expect.poll(async () => Number(await frame(page).getAttribute("data-seg")), { timeout: 30_000 }).toBeGreaterThan(lastReady);
  await expect(page.getByTestId("visualizing")).toHaveCount(0);
});

test("before the first step: the tutor prepares the lesson (place in the queue)", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeStream(page, [{ type: "wait", position: 3 }], [
    { type: "header", header: raw.header },
    ...steps(raw.steps),
    { type: "end", status: "valide" },
  ]);
  await page.goto("/lecon/nouvelle?enonce=cone&vitesse=10");
  await expect(page.getByTestId("live-waiting")).toHaveText(/place 3/, { timeout: 60_000 });
  await release(page);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await expect(page.locator('[data-action="start"]')).toBeVisible();
});

test("a lesson that could not be written says so", async ({ page }) => {
  await fakeStream(page, [{ type: "end", status: "echec", reason: "timeout" }], []);
  await page.goto("/lecon/nouvelle?enonce=x");
  await expect(page.getByTestId("live-error")).toHaveText(/n'a pas réussi/, { timeout: 60_000 });
});

/** Replaces fetch("/api/generation/lecon"): call n gets the events of batches[n] at once. */
async function fakeStreams(page: Page, batches: Ev[][]) {
  await page.addInitScript(
    ({ batches }) => {
      const w = window as unknown as { __liveBodies: string[] };
      w.__liveBodies = [];
      const orig = window.fetch.bind(window);
      window.fetch = async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = typeof input === "string" ? input : input instanceof URL ? input.href : input.url;
        if (!url.includes("/api/generation/lecon")) return orig(input, init);
        const events = batches[w.__liveBodies.length] ?? [];
        w.__liveBodies.push(String(init?.body));
        const enc = new TextEncoder();
        const text = events.map((ev) => `event: ${ev.type}\ndata: ${JSON.stringify(ev)}\n\n`).join("");
        return new Response(enc.encode(text), { status: 200, headers: { "content-type": "text/event-stream" } });
      };
    },
    { batches },
  );
}

const bodies = async (page: Page) =>
  (await page.evaluate(() => (window as unknown as { __liveBodies: string[] }).__liveBodies)).map((b) => JSON.parse(b));

test("without a statement, a small form starts the lesson (S08j)", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeStreams(page, [[{ type: "header", header: raw.header }, ...steps(raw.steps), { type: "end", status: "valide" }]]);
  await page.goto("/lecon/nouvelle");
  const form = page.getByTestId("live-form");
  await expect(form).toBeVisible({ timeout: 60_000 });
  await expect(form.locator('[data-action="live-start"]')).toBeDisabled();
  await form.getByText("Une notion").click();
  await expect(form.getByText("Guide-moi")).toHaveCount(0); // stops: « Mon exercice » only
  await form.getByText("Mon exercice").click();
  await form.locator("textarea").fill("Un réservoir conique se remplit…");
  await form.locator('input[name="niveau"]').fill("L1");
  await form.getByText("Explique-moi").click();
  await page.screenshot({ path: "e2e/captures/nouvelle-formulaire.png" });
  await form.locator('[data-action="live-start"]').click();
  await expect(page).toHaveURL(/enonce=Un\+r%C3%A9servoir/);
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  expect((await bodies(page))[0]).toEqual({ statement: "Un réservoir conique se remplit…", mode: "exercise", level: "L1", stops: "explique" });
});

test("a lesson stopped early: « Réessayer la suite » goes on from the missing step (S08j)", async ({ page }) => {
  const raw = await reservoir(page);
  const cut = 2;
  await fakeStreams(page, [
    [{ type: "header", header: raw.header }, ...steps(raw.steps.slice(0, cut)), { type: "end", status: "partiel", reason: "stream" }],
    [...steps(raw.steps.slice(cut)), { type: "end", status: "valide" }],
  ]);
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await page.locator('[data-action="start"]').click();
  const card = page.getByTestId("live-stop");
  // what was received is played first; the card comes at the missing part
  await expect(card).toBeVisible({ timeout: 120_000 });
  await expect(card).toContainText("Gribou n'a pas pu finir ce tableau.");
  await expect(card).toContainText("rien n'est décompté pour la suite");
  await expect(page.getByTestId("visualizing")).toHaveCount(0);
  await page.screenshot({ path: "e2e/captures/nouvelle-arret.png" });
  await card.locator('[data-action="retry-live"]').click();
  await expect(card).toHaveCount(0);
  const sent = await bodies(page);
  expect(sent).toHaveLength(2);
  expect(sent[1].statement).toBe("x");
  expect(sent[1].resume.steps.map((s: { id: string }) => s.id)).toEqual(raw.steps.slice(0, cut).map((s) => s.id));
  expect(sent[1].resume.header.title).toBe((raw.header as { title: string }).title);
  // the rest comes and the lesson goes on to its end
  await expect(frame(page)).toHaveAttribute("data-step", raw.steps[cut].id, { timeout: 120_000 });
});

test("a lesson stopped early: « Terminer la leçon » ends it there (S08j)", async ({ page }) => {
  const raw = await reservoir(page);
  await fakeStreams(page, [
    [{ type: "header", header: raw.header }, ...steps(raw.steps.slice(0, 1)), { type: "end", status: "echec", reason: "stream" }],
  ]);
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(frame(page)).toBeVisible({ timeout: 60_000 });
  await page.locator('[data-action="start"]').click();
  const card = page.getByTestId("live-stop");
  await expect(card).toBeVisible({ timeout: 120_000 });
  await card.locator('[data-action="finish-live"]').click();
  await expect(card).toHaveCount(0);
  await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 30_000 });
  expect(await bodies(page)).toHaveLength(1);
});
