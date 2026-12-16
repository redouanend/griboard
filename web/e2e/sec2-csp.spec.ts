// SEC2 (review SEC1, point 17): the CSP of each page has a nonce and no 'unsafe-inline' for
// scripts, and no page breaks: no CSP violation reported by the browser, the pages hydrate
// (the home form, the lesson board with its MathJax formulas, the offers, the sign-in page).
import { expect, test, type Page } from "@playwright/test";

async function watch(page: Page): Promise<string[]> {
  const seen: string[] = [];
  page.on("console", (m) => {
    if (/Content Security Policy|Refused to (execute|load)/i.test(m.text())) seen.push(m.text());
  });
  await page.addInitScript(() => {
    document.addEventListener("securitypolicyviolation", (e) =>
      console.error(`Content Security Policy violation: ${e.violatedDirective} ${e.blockedURI}`),
    );
  });
  return seen;
}

test("each page carries its own nonce, without 'unsafe-inline' for scripts", async ({ request }) => {
  const nonces = new Set<string>();
  for (const path of ["/", "/lecon/nouvelle", "/offres", "/connexion", "/lecon/cone"]) {
    const res = await request.get(path);
    expect(res.status()).toBe(200);
    const policy = res.headers()["content-security-policy"] ?? "";
    const script = policy.split("; ").find((d) => d.startsWith("script-src")) ?? "";
    expect(script).toMatch(/^script-src 'self' 'nonce-[A-Za-z0-9+/=]+' 'strict-dynamic'$/);
    nonces.add(script);
    const html = await res.text();
    const nonce = /'nonce-([^']+)'/.exec(script)![1];
    const tags = [...html.matchAll(/<script\b[^>]*>/g)].map((m) => m[0]).filter((t) => !t.includes("ld+json"));
    expect(tags.length).toBeGreaterThan(0);
    for (const tag of tags) expect(tag).toContain(`nonce="${nonce}"`);
  }
  expect(nonces.size).toBe(5); // a new nonce per request
});

test("no CSP violation: home, lesson with formulas, offers, sign-in", async ({ page }) => {
  const seen = await watch(page);
  await page.goto("/");
  await expect(page.getByTestId("time-pill")).toBeVisible({ timeout: 60_000 });
  await page.goto("/lecon/cone?vitesse=10");
  await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
  await expect(page.locator(".lesson-frame svg svg").first()).toBeAttached({ timeout: 30_000 }); // MathJax
  await page.goto("/offres");
  await expect(page.locator("main")).toBeVisible();
  await page.goto("/connexion");
  await expect(page.locator("main")).toBeVisible();
  await page.waitForTimeout(500);
  expect(seen).toEqual([]);
});
