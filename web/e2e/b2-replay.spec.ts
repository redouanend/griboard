// B2: share the replay of a board. From « Mes tableaux »: « Partager le replay » (with or without
// my questions), the public link opened by someone without an account (title and preview for
// the networks, « Essayer Griboard », the board played without any call to a model or a voice),
// « Arrêter le partage » kills the link. From the end of a lesson: « Partager » makes the link.
// The lesson is simulated (fil-fake.ts, the example « reservoir »): no call to any model.
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir } from "./fil-fake";

test.use({ viewport: { width: 1280, height: 800 } });

const csrf = async (page: Page) => (await page.context().cookies()).find((c) => c.name === "gb_csrf")?.value ?? "";

async function keptBoard(page: Page, id: string): Promise<string> {
  const raw = await reservoir(page);
  raw.steps[0].beats[0].say = "Bonjour Léa, regarde ce réservoir.";
  const board = {
    id, title: raw.header.title.slice(0, 120), mode: "exercise", subject: "maths",
    date: new Date().toISOString(), state: "terminee", query: "enonce=r%C3%A9servoir",
  };
  const put = await page.request.put(`/api/tableaux/${id}`, { data: board, headers: { "X-CSRF-Token": await csrf(page) } });
  expect(put.ok()).toBe(true);
  await page.evaluate(({ id, raw }) => {
    localStorage.setItem(`griboard.lecon.${id}`, JSON.stringify({ v: 1, header: raw.header, steps: raw.steps }));
    localStorage.setItem("griboard.lecons", JSON.stringify([id]));
    const events = [{ step: raw.steps[0].id, kind: "question", text: "Pourquoi un cône, Léa ?" }];
    localStorage.setItem(`griboard.fil.${id}`, JSON.stringify({ events, hidden: [] }));
  }, { id, raw });
  return raw.header.title;
}

test("share from « Mes tableaux », watch without an account, stop the link", async ({ page, browser }) => {
  await page.goto("/");
  await page.request.get("/api/auth/moi"); // the CSRF cookie first
  await signIn(page);
  const id = `b2e2e${Date.now()}`;
  const title = await keptBoard(page, id);
  await page.goto("/tableaux");
  const row = page.locator(`[data-board-share="${id}"]`);
  await row.locator('[data-action="board-replay-share"]').click();
  const dialog = page.getByTestId("replay-dialog");
  await expect(dialog).toBeVisible();
  await expect(dialog).toContainText("Inclure mes questions");
  await dialog.getByTestId("replay-questions").check();
  await dialog.locator('[data-action="replay-create"]').click();
  const link = dialog.getByTestId("replay-link").locator("input");
  await expect(link).toHaveValue(/\/replay\/[A-Za-z0-9_-]{22}$/, { timeout: 30_000 });
  const url = await link.inputValue();
  await page.keyboard.press("Escape");
  await expect(row.locator('[data-action="board-replay-copy"]')).toBeVisible();
  await expect(row.locator('[data-action="board-replay-stop"]')).toBeVisible();

  // someone without an account opens the link
  const other = await browser.newContext({ viewport: { width: 1280, height: 800 } });
  const viewer = await other.newPage();
  const calls: string[] = [];
  viewer.on("request", (r) => {
    const u = r.url();
    // the list of the tutors is read (settings), but nothing is said: no « dire », no lesson
    if (/\/api\/(generation|fin|entree)\//.test(u) || /\/api\/voix\/.*\/dire\//.test(u)) calls.push(u);
  });
  await viewer.goto(url);
  await expect(viewer.locator('meta[property="og:title"]')).toHaveAttribute("content", new RegExp("replay Griboard"));
  await expect(viewer.locator('meta[property="og:image"]').first()).toHaveAttribute("content", /^https?:\/\//);
  await expect(viewer.locator('meta[name="robots"]')).toHaveAttribute("content", /noindex/);
  await expect(viewer.getByTestId("replay-start")).toContainText(title.slice(0, 20), { timeout: 60_000 });
  await expect(viewer.locator('[data-action="replay-try"]')).toHaveText("Essayer Griboard");
  await viewer.locator('[data-action="replay-play"]').click();
  await expect(viewer.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(viewer);
  await expect(viewer.locator(".lesson-frame svg.board [data-el]").first()).toBeAttached({ timeout: 30_000 });
  const html = await viewer.content();
  expect(html).not.toContain("Léa");
  const body = await (await viewer.request.get(url.replace("/replay/", "/api/replay/"))).text();
  expect(body).not.toContain("Léa");
  expect(body).toContain("Pourquoi un cône");
  await viewer.waitForTimeout(1500);
  expect(calls).toEqual([]); // nothing asked to a model nor to a voice

  // the owner stops it: the link is dead at once
  await row.locator('[data-action="board-replay-stop"]').click();
  await expect(row.locator('[data-action="board-replay-share"]')).toBeVisible();
  await viewer.goto(url);
  await expect(viewer.getByTestId("replay-error")).toContainText("arrêté de le partager", { timeout: 30_000 });
  await other.close();
});

test("« Partager » at the end of a lesson makes the link, without my questions by default", async ({ page }) => {
  await page.goto("/");
  await page.request.get("/api/auth/moi"); // the CSRF cookie first
  await signIn(page);
  await page.route("**/api/fin/**", (route) => route.fulfill({ json: { note: null, recap: false } }));
  await fakeFil(page, { raw: await reservoir(page) });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await page.waitForTimeout(1500);
  await page.locator('[data-action="end-lesson"]').click();
  await page.getByTestId("finish-confirm").locator('[data-action="end-lesson-confirm"]').click();
  await expect(page.getByTestId("end-card")).toBeVisible({ timeout: 30_000 });
  await page.locator('[data-action="end-share"]').click();
  const dialog = page.getByTestId("replay-dialog");
  await expect(dialog.getByTestId("replay-questions")).not.toBeChecked();
  await dialog.locator('[data-action="replay-create"]').click();
  await expect(dialog.getByTestId("replay-link").locator("input")).toHaveValue(/\/replay\//, { timeout: 30_000 });
  const token = (await dialog.getByTestId("replay-link").locator("input").inputValue()).split("/replay/")[1];
  const out = await (await page.request.get(`/api/replay/${token}`)).json();
  expect(out.questions).toBeUndefined();
  expect(out.apercu).toMatch(/^\/api\/replay\/.+\/apercu\.jpg$/); // the board drawn as a preview
  const img = await page.request.get(out.apercu);
  expect(img.headers()["content-type"]).toBe("image/jpeg");
});
