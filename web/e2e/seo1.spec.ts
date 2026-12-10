// SEO1: the tab of a lesson says the title of its board (changed with another notion); the head
// of the public pages (title, description, shared card, icons) and the private ones (noindex);
// the page of the offers. Simulated lesson (fil-fake.ts), nothing paid.
import { expect, test, type Page } from "@playwright/test";

import { begin, fakeFil, reservoir, type Step } from "./fil-fake";

const API = process.env.E2E_API_URL ?? `http://localhost:${process.env.PW_API_PORT ?? 8000}`;

test.use({ viewport: { width: 1280, height: 720 } });

async function ask(page: Page, text: string) {
  await page.keyboard.press("c");
  const bar = page.getByTestId("answer-bar");
  await bar.getByLabel("Ta question").fill(text);
  await bar.getByRole("button", { name: "Envoyer" }).click();
}

const NEW = [{ id: "s2", title: "Le boosting", kind: "explain", dur: 40 }];
const STEPS: Step[] = [
  { id: "s2", kind: "explain", beats: [{ say: "On passe au boosting.", do: [{ do: "draw", el: { type: "text", id: "s2_b", text: "Boosting" } }] }] } as unknown as Step,
];

test("SEO1: the tab says the title of the board, and the new one after another notion", async ({ page }) => {
  const raw = await reservoir(page);
  raw.header.title = "Le bagging";
  await fakeFil(page, { raw, hand: "D'accord, on passe au boosting.", replan: { plan: NEW, steps: STEPS, titre: "Le boosting" } });
  await page.goto("/lecon/nouvelle?enonce=x&vitesse=1&deroule=expose");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await begin(page);
  await expect(page).toHaveTitle("Le bagging · Griboard", { timeout: 30_000 });
  await expect(page.locator(".lesson-frame")).toHaveAttribute("data-step", "s1", { timeout: 30_000 });
  await ask(page, "explique plutôt le boosting");
  await expect(page).toHaveTitle("Le boosting · Griboard", { timeout: 30_000 });
});

test("SEO1: an example lesson says the title of its board", async ({ page }) => {
  const res = await page.request.get(`${API}/scenario/exemples/cone`);
  const title = ((await res.json()) as { header: { title: string } }).header.title;
  await page.goto("/lecon/cone");
  await expect(page).toHaveTitle(`${title.replace(/\s+/g, " ").trim()} · Griboard`, { timeout: 60_000 });
});

/** The head of a page as served (before any script). */
async function head(page: Page, path: string) {
  const html = await (await page.request.get(path)).text();
  const meta = (attr: string, name: string) => html.match(new RegExp(`<meta ${attr}="${name}" content="([^"]*)"`))?.[1] ?? null;
  return {
    title: html.match(/<title>([^<]*)<\/title>/)?.[1] ?? "",
    description: meta("name", "description"),
    robots: meta("name", "robots"),
    ogImage: meta("property", "og:image"),
    canonical: html.match(/<link rel="canonical" href="([^"]*)"/)?.[1] ?? null,
    jsonLd: [...html.matchAll(/<script type="application\/ld\+json">([^<]*)<\/script>/g)].map((m) => JSON.parse(m[1]) as { "@type": string }),
    icons: [...html.matchAll(/<link rel="(icon|apple-touch-icon|manifest)"[^>]*href="([^"]*)"/g)].map((m) => m[1]),
  };
}

test("SEO1: public pages indexed with their card, private pages never", async ({ page }) => {
  for (const [path, title] of [["/", "Griboard · Ton prof particulier, à tout moment"], ["/offres", "Offres et prix · Griboard"], ["/cgu", "CGU · Griboard"], ["/mentions-legales", "Mentions légales · Griboard"]]) {
    const h = await head(page, path);
    expect(h.title, path).toBe(title);
    expect(h.description, path).toBeTruthy();
    expect(h.robots, path).toBeNull();
    expect(h.ogImage, path).toContain("/opengraph-image.png");
    expect(h.canonical, path).toContain(path === "/" ? "griboard.fr" : path);
    expect(h.icons, path).toEqual(expect.arrayContaining(["icon", "apple-touch-icon", "manifest"]));
  }
  expect((await head(page, "/")).jsonLd.map((d) => d["@type"])).toContain("Organization");
  expect((await head(page, "/offres")).jsonLd.map((d) => d["@type"])).toContain("Product");
  for (const [path, title] of [["/tableaux", "Mes tableaux · Griboard"], ["/compte", "Mon compte · Griboard"], ["/lecon/nouvelle", "Nouvelle leçon · Griboard"], ["/lecon/cone", "Leçon · Griboard"], ["/admin", "Admin · Griboard"]]) {
    const h = await head(page, path);
    expect(h.title, path).toBe(title);
    expect(h.robots, path).toContain("noindex");
  }
  const robots = await (await page.request.get("/robots.txt")).text();
  expect(robots).toContain("Disallow: /api/");
  expect(robots).toContain("Sitemap: https://griboard.fr/sitemap.xml");
  const sitemap = await (await page.request.get("/sitemap.xml")).text();
  expect(sitemap).toContain("<loc>https://griboard.fr/offres</loc>");
  expect(sitemap).not.toContain("/lecon");
  const manifest = await (await page.request.get("/manifest.webmanifest")).json();
  expect(manifest.theme_color).toBe("#0E8C96");
  for (const f of ["/favicon.ico", "/icon.svg", "/apple-icon.png", "/icon-192.png", "/icon-512.png", "/opengraph-image.png"]) {
    expect((await page.request.get(f)).status(), f).toBe(200);
  }
});

test("SEO1: the page of the offers shows the grid and opens « Passer à Major »", async ({ page }) => {
  await page.goto("/");
  await page.getByTestId("legal-footer").locator('[data-link="offres"]').click();
  await expect(page).toHaveURL(/\/offres$/);
  await expect(page.getByTestId("offres-page").locator("h1")).toHaveText("Les offres");
  await expect(page.locator(".offres-grid > li")).toHaveCount(3);
  await expect(page.locator('.offres-grid > li[data-offre="plus"]')).toHaveClass(/featured/);
  await expect(page.getByTestId("offres-pass")).toContainText("Pass");
  await page.locator('[data-action="offres-choose"]').click();
  await expect(page.getByRole("dialog")).toBeVisible();
  await page.screenshot({ path: "e2e/captures/seo1-offres.png", fullPage: true });
});
