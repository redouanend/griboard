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

test("a lesson that could not be written, and a missing statement, say so", async ({ page }) => {
  await fakeStream(page, [{ type: "end", status: "echec", reason: "timeout" }], []);
  await page.goto("/lecon/nouvelle?enonce=x");
  await expect(page.getByTestId("live-error")).toHaveText(/n'a pas réussi/, { timeout: 60_000 });
  await page.goto("/lecon/nouvelle");
  await expect(page.getByTestId("live-error")).toHaveText(/Aucun énoncé/, { timeout: 60_000 });
});
