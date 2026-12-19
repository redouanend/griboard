// MOB1: the site on a phone. (1) The lesson played upright (portrait) from start to end: no
// « Tourne ton téléphone », the board on top, the subtitle under it, the bar at the bottom; a
// typed answer with the keyboard simulated (`visualViewport` shrunk): the field stays above it.
// (2) With MOB1_SHOTS=avant|apres: captures of every page on 3 phones upright and one in
// landscape, in docs/recette/mob1/<avant|apres>/ (ignored by git), for the before/after page.
// The lesson is simulated (fil-fake.ts, the example « reservoir »): no call to any model.
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir, type Step } from "./fil-fake";

const frame = (page: Page) => page.locator(".lesson-frame");
const bar = (page: Page) => page.getByTestId("answer-bar");

/** A keyboard of `px` pixels simulated: the visual viewport shrinks (as on a phone), the
 * layout viewport stays (iOS Safari, Chrome by default). `0` closes it. */
async function keyboard(page: Page, px: number): Promise<void> {
  await page.evaluate((px) => {
    const w = window as unknown as { __kb?: number };
    w.__kb = px;
    window.visualViewport?.dispatchEvent(new Event("resize"));
  }, px);
}
async function fakeKeyboard(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const vv = window.visualViewport;
    if (!vv) return;
    const w = window as unknown as { __kb?: number };
    const real = Object.getOwnPropertyDescriptor(VisualViewport.prototype, "height")!;
    Object.defineProperty(vv, "height", { configurable: true, get: () => (real.get!.call(vv) as number) - (w.__kb ?? 0) });
  });
}

const practice = {
  plan: [{ id: "x1e1", title: "Entraînement : l'énoncé", kind: "explain", dur: 10 }],
  steps: [
    { id: "x1e1", kind: "explain", beats: [{ say: "Voici un exercice du même type.", do: [{ do: "section", title: "Entraînement : à toi de jouer", blank: true }, { do: "draw", el: { type: "text", id: "x1enonce", text: "Un cône de hauteur 3 m se remplit à 2 m³/min : à quelle vitesse monte l'eau ?" } }] }] },
  ] as unknown as Step[],
};

test.describe("MOB1: the lesson upright", () => {
  test.use({ viewport: { width: 390, height: 844 }, isMobile: true, hasTouch: true });

  test("played in portrait from start to end, a typed answer above the keyboard", async ({ page }) => {
    test.setTimeout(400_000);
    await fakeKeyboard(page);
    await signIn(page);
    await fakeFil(page, { raw: await reservoir(page), practice, stamp: true });
    await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
    await expect(frame(page)).toBeVisible({ timeout: 60_000 });
    await begin(page);
    // no « Tourne ton téléphone »: the lesson plays
    await expect(page.getByRole("alertdialog", { name: "Tourne ton téléphone" })).toHaveCount(0);
    await expect(page.locator(".lesson")).toHaveAttribute("data-portrait", "1");
    await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 30_000 });
    // the board on top, full width (the paper under the bands is covered by them); the
    // controls at the bottom, within reach of the thumb; the subtitle in its band, 2 lines at most
    const box = (await frame(page).boundingBox())!;
    expect(box.x).toBeLessThanOrEqual(1);
    expect(box.width).toBeGreaterThanOrEqual(388);
    const band = await page.locator(".lesson").evaluate((el) => {
      const cs = getComputedStyle(el);
      return parseFloat(cs.getPropertyValue("--foot-h")) + parseFloat(cs.getPropertyValue("--sub-band"));
    });
    const boardBottom = 844 - band;
    expect(boardBottom).toBeGreaterThan(844 * 0.6); // most of the screen is board
    const pill = (await page.locator(".bottom-right").boundingBox())!;
    expect(pill.y + pill.height).toBeGreaterThan(844 - 90);
    expect(pill.y).toBeGreaterThanOrEqual(boardBottom);
    const ask = (await page.locator('[data-action="ask"]').boundingBox())!;
    expect(ask.y).toBeGreaterThanOrEqual(boardBottom);
    await expect(page.locator(".subtitle .pill").first()).toBeVisible({ timeout: 30_000 });
    const sub = (await page.locator(".subtitle .pill").first().boundingBox())!;
    expect(sub.y).toBeGreaterThanOrEqual(boardBottom - 1);
    expect(sub.y + sub.height).toBeLessThanOrEqual(ask.y + 1);
    expect(sub.height).toBeLessThan(2 * 15 * 1.35 + 14);
    // MOB2: 3 s without a touch while it plays: the bars fade (≈ 30 %); a touch: sharp again
    await expect(page.locator(".lesson")).toHaveAttribute("data-fade", "1", { timeout: 10_000 });
    expect(Number(await page.locator(".lesson-top").evaluate((el) => getComputedStyle(el).opacity))).toBeLessThan(0.5);
    await page.locator(".lesson-top").dispatchEvent("pointerdown", { bubbles: true });
    await expect(page.locator(".lesson")).not.toHaveAttribute("data-fade", "1");
    // the camera keeps the text readable: the view is narrower than the notebook (≈ 700 px)
    await page.waitForTimeout(4000);
    await page.screenshot({ path: "e2e/captures/mob1-portrait.png" });
    const viewW = () => frame(page).locator("svg.board").first().evaluate((svg) => (svg as SVGSVGElement).viewBox.baseVal?.width ?? 0);
    await expect.poll(viewW, { timeout: 30_000 }).toBeLessThan(1200);
    // MOB2: − and + never over the « Au programme » (top right): at the bottom of the board
    const zoom = (await page.locator(".zoom-ctl").boundingBox())!;
    expect(zoom.y).toBeGreaterThan(844 / 2);
    expect(zoom.y + zoom.height).toBeLessThanOrEqual(boardBottom + 1);
    // every control of the bottom band can be touched (36 px: smaller after MOB1, Redouane 16/12)
    for (const b of await page.locator(".lesson-controls button:visible").all()) {
      const r = (await b.boundingBox())!;
      expect(Math.min(r.width, r.height), await b.getAttribute("aria-label") ?? "").toBeGreaterThanOrEqual(34);
    }
    // the question of s3: typed, with the keyboard open
    await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 120_000 });
    await page.waitForTimeout(3500);
    await expect(page.locator(".lesson")).not.toHaveAttribute("data-fade", "1"); // the bar waits: sharp
    const input = bar(page).locator("input");
    await input.click();
    await keyboard(page, 330);
    await input.fill("augmente");
    await page.waitForTimeout(300);
    await page.screenshot({ path: "e2e/captures/mob1-clavier.png" });
    const field = (await input.boundingBox())!;
    expect(field.y + field.height).toBeLessThanOrEqual(844 - 330);
    expect(field.y).toBeGreaterThanOrEqual(0);
    await bar(page).locator('[data-action="send"]').click();
    await keyboard(page, 0);
    await expect(bar(page).locator('[data-testid="verdict"], .ko, .ok').first()).toBeVisible({ timeout: 30_000 });
    // to the end (the other questions: « Voir la solution »); the exercise offered
    for (let i = 0; i < 300 && (await frame(page).getAttribute("data-status")) !== "ended"; i++) {
      const solution = bar(page).locator('[data-action="solution"]');
      if ((await frame(page).getAttribute("data-status")) === "waiting" && (await solution.isVisible())) await solution.click({ timeout: 5000 });
      await page.waitForTimeout(1000);
    }
    await expect(frame(page)).toHaveAttribute("data-status", "ended");
    await expect(page.getByTestId("quick-answers").getByRole("button", { name: "Oui" })).toBeVisible({ timeout: 30_000 });
    await expect(page.getByRole("alertdialog", { name: "Tourne ton téléphone" })).toHaveCount(0);
    // nothing scrolls sideways
    expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1)).toBe(true);
  });
});

test.describe("MOB2: the card « Avec qui tu veux travailler ? » on an iPhone with Safari's bars", () => {
  test.use({ viewport: { width: 393, height: 660 }, isMobile: true, hasTouch: true });

  test("under the logo, its button always seen, its list scrolls inside", async ({ page }) => {
    await signIn(page);
    await fakeFil(page, { raw: await reservoir(page) });
    await page.goto("/");
    await page.locator("#home-ask").fill("Un réservoir conique se remplit à 2 m³/min. À quelle vitesse monte l'eau ?");
    await page.locator('[data-action="home-start"]').click();
    const card = page.getByTestId("tutor-choice");
    await expect(card).toHaveAttribute("data-mode", "first", { timeout: 30_000 });
    const logo = (await page.getByTestId("tutor-choice-logo").boundingBox())!;
    const box = (await card.locator(".tutor-choice-card").boundingBox())!;
    expect(box.y).toBeGreaterThanOrEqual(logo.y + logo.height); // never under the logo
    expect(box.y + box.height).toBeLessThanOrEqual(660 + 1); // nothing cut below
    const go = (await card.locator('[data-action="tutor-go"]').boundingBox())!;
    expect(go.y + go.height).toBeLessThanOrEqual(660);
    expect(go.y).toBeGreaterThanOrEqual(box.y);
    // the list scrolls inside the card, the button stays
    await card.locator(".tutor-choice-card").evaluate((el) => el.scrollTo(0, 0));
    const top = (await card.locator('[data-action="tutor-go"]').boundingBox())!;
    expect(Math.abs(top.y - go.y)).toBeLessThan(2);
  });
});

// --- Captures (MOB1_SHOTS=avant|apres) ---------------------------------------------------------

const SHOTS = process.env.MOB1_SHOTS;
const DEVICES = [
  { key: "se", viewport: { width: 375, height: 667 } },
  { key: "i14", viewport: { width: 390, height: 844 } },
  { key: "android", viewport: { width: 360, height: 800 } },
  { key: "paysage", viewport: { width: 844, height: 390 } },
  { key: "i15", viewport: { width: 393, height: 852 } }, // MOB2: Redouane's iPhone
  { key: "i15safari", viewport: { width: 393, height: 660 } }, // MOB2: what Safari leaves of it
  { key: "i15paysage", viewport: { width: 852, height: 393 } }, // MOB2: sideways
  { key: "i15paysage-safari", viewport: { width: 730, height: 333 } }, // MOB2: sideways, bars
];
/** MOB2: the folder of the captures (docs/recette/<dir>/<avant|apres>/), mob1 by default. */
const DIR = process.env.MOB_DIR ?? "mob1";
const ONLY = process.env.MOB1_DEVICE;
const HOME_MODES = ["notion", "exercise", "exam"]; // one device at a time (a loaded machine)

/** What a phone user meets on the page shown: sideways scroll, targets under 44 px, text under
 * 14 px, controls cut by the screen's edges. */
async function audit(page: Page) {
  return page.evaluate(() => {
    const name = (el: Element) => {
      const t = el.getAttribute("data-action") ?? el.getAttribute("data-testid") ?? el.getAttribute("aria-label") ?? (el.textContent ?? "").trim().slice(0, 24);
      return `${el.tagName.toLowerCase()}${typeof el.className === "string" && el.className ? "." + el.className.split(/\s+/)[0] : ""}[${t}]`;
    };
    const vw = window.innerWidth;
    const seen = (el: Element) => {
      const cs = getComputedStyle(el);
      const r = el.getBoundingClientRect();
      return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.opacity !== "0" && !el.closest("[aria-hidden='true'], svg.board, .lesson-frame svg");
    };
    const small: string[] = [];
    for (const el of Array.from(document.querySelectorAll("button, a[href], input:not([type=hidden]), select, textarea, [role=button], summary, label:has(input[type=checkbox]), label:has(input[type=radio])"))) {
      if (!seen(el) || el.closest("label:has(input)") !== el && el.matches("input[type=checkbox], input[type=radio]")) continue;
      const r = el.getBoundingClientRect();
      // a link inside a sentence is text, not a target
      if (el.tagName === "A" && getComputedStyle(el).display === "inline" && el.parentElement && (el.parentElement.textContent ?? "").length > (el.textContent ?? "").length + 20) continue;
      if (Math.min(r.width, r.height) < 43.5) small.push(`${name(el)} ${Math.round(r.width)}×${Math.round(r.height)}`);
    }
    const tiny: string[] = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = walker.nextNode(); n; n = walker.nextNode()) {
      const p = n.parentElement;
      if (!p || !n.textContent?.trim() || !seen(p) || p.closest("script, style, svg")) continue;
      const fs = parseFloat(getComputedStyle(p).fontSize);
      if (fs < 13.5) tiny.push(`${name(p)} ${fs}px`);
    }
    const cut: string[] = [];
    for (const el of Array.from(document.querySelectorAll("button, a[href], input, p, h1, h2, h3, li"))) {
      if (!seen(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.left < -1 || r.right > vw + 1) cut.push(`${name(el)} ${Math.round(r.left)}→${Math.round(r.right)}`);
    }
    const root = document.scrollingElement ?? document.documentElement;
    return {
      sideways: root.scrollWidth > root.clientWidth + 1 ? root.scrollWidth - root.clientWidth : 0,
      small: Array.from(new Set(small)), tiny: Array.from(new Set(tiny)), cut: Array.from(new Set(cut)),
      rotate: !!document.querySelector(".rotate"),
    };
  });
}

async function tryTo(what: string, fn: () => Promise<unknown>): Promise<void> {
  try {
    await fn();
  } catch (e) {
    console.log(`MOB1 ${what}: ${String(e).split("\n")[0]}`);
  }
}

for (const d of DEVICES) {
  test.describe(`captures ${d.key}`, () => {
    test.skip(!SHOTS || (!!ONLY && ONLY !== d.key), "MOB1_SHOTS not set");
    test.use({ viewport: d.viewport, isMobile: true, hasTouch: true });
    const shot = async (page: Page, name: string, full = false) => {
      await page.waitForTimeout(500);
      await page.screenshot({ path: `../docs/recette/${DIR}/${SHOTS}/${d.key}__${name}.png`, fullPage: full });
      const { writeFileSync } = await import("node:fs");
      writeFileSync(`../docs/recette/${DIR}/${SHOTS}/${d.key}__${name}.json`, JSON.stringify(await audit(page)));
    };

    test("pages", async ({ page }) => {
      test.setTimeout(300_000);
      // MOB2: the card « Avec qui tu veux travailler ? » (first lesson, no tutor kept)
      await tryTo("tutor card", async () => {
        await signIn(page);
        await fakeFil(page, { raw: await reservoir(page) });
        await page.goto("/");
        await page.locator("#home-ask").fill("Un réservoir conique se remplit à 2 m³/min. À quelle vitesse monte l'eau ?");
        await page.locator('[data-action="home-start"]').click();
        await expect(page.getByTestId("tutor-choice")).toHaveAttribute("data-mode", "first", { timeout: 30_000 });
        await shot(page, "fenetre-tuteur");
        await page.context().clearCookies();
      });
      for (const mode of ["", ...HOME_MODES]) {
        await tryTo(`home ${mode}`, async () => {
          await page.goto("/");
          await page.waitForLoadState("networkidle").catch(() => {});
          if (mode) await page.locator(`.home-modes [data-mode="${mode}"]`).click({ timeout: 3000 });
          await shot(page, `accueil${mode ? "-" + mode : ""}`, !mode);
        });
      }
      await tryTo("major", async () => {
        await page.goto("/");
        await page.locator('[data-action="major-open"]').first().click({ timeout: 5000 });
        await shot(page, "fenetre-major");
      });
      for (const path of ["/connexion", "/offres", "/mentions-legales", "/cgu", "/cgv", "/confidentialite"]) {
        await tryTo(path, async () => {
          await page.goto(path);
          await page.waitForLoadState("networkidle").catch(() => {});
          await shot(page, path.slice(1), true);
        });
      }
      // a free account
      await signIn(page);
      for (const path of ["/compte", "/tableaux", "/examen"]) {
        await tryTo(path, async () => {
          await page.goto(path);
          await page.waitForLoadState("networkidle").catch(() => {});
          await shot(page, `${path.slice(1)}-gratuit`, true);
        });
      }
      await tryTo("compteur", async () => {
        await page.goto("/offres");
        await page.locator('[data-action="time-window-open"]').first().click({ timeout: 5000 });
        await shot(page, "fenetre-compteur");
      });
      await tryTo("rappels", async () => {
        const me = (await (await page.request.get("/api/auth/moi")).json()) as { eleve: { id: string } };
        const { createHmac } = await import("node:crypto");
        const sig = createHmac("sha256", "griboard-rappels-dev").update(`griboard-rappels-v1:${me.eleve.id}`).digest("hex").slice(0, 32);
        await page.goto(`/rappels?jeton=${encodeURIComponent(`${me.eleve.id}.${sig}`)}`);
        await page.waitForLoadState("networkidle").catch(() => {});
        await shot(page, "rappels", true);
      });
      await tryTo("replay", async () => {
        const id = `mob1${Date.now()}`;
        const raw = await reservoir(page);
        const csrf = (await page.context().cookies()).find((c) => c.name === "gb_csrf")?.value ?? "";
        await page.request.put(`/api/tableaux/${id}`, { data: { id, title: raw.header.title.slice(0, 120), mode: "exercise", subject: "maths", date: new Date().toISOString(), state: "terminee", query: "enonce=x" }, headers: { "X-CSRF-Token": csrf } });
        await page.evaluate(({ id, raw }) => {
          localStorage.setItem(`griboard.lecon.${id}`, JSON.stringify({ v: 1, header: raw.header, steps: raw.steps }));
          localStorage.setItem("griboard.lecons", JSON.stringify([id]));
        }, { id, raw });
        await page.goto("/tableaux");
        await page.waitForLoadState("networkidle").catch(() => {});
        await shot(page, "tableaux-avec", true);
        await page.locator(`[data-board-share="${id}"] [data-action="board-replay-share"]`).click({ timeout: 5000 });
        await shot(page, "fenetre-replay");
        await page.getByTestId("replay-dialog").locator('[data-action="replay-create"]').click();
        const link = page.getByTestId("replay-dialog").getByTestId("replay-link").locator("input");
        await expect(link).toHaveValue(/\/replay\//, { timeout: 30_000 });
        await page.goto(new URL(await link.inputValue()).pathname);
        await page.waitForLoadState("networkidle").catch(() => {});
        await shot(page, "replay");
      });
      await tryTo("cgu window", async () => {
        await page.route(/\/api\/auth\/moi$/, async (route) => {
          const res = await route.fetch();
          const me = await res.json();
          if (me?.eleve) me.eleve.cgu_a_accepter = true;
          await route.fulfill({ response: res, json: me });
        });
        await page.goto("/");
        await expect(page.getByTestId("terms-dialog")).toBeVisible({ timeout: 10_000 });
        await shot(page, "fenetre-cgu");
        await page.unroute(/\/api\/auth\/moi$/);
      });
      // a subscriber (the simulated Checkout)
      await tryTo("abonne", async () => {
        await page.context().clearCookies();
        await signIn(page);
        const csrf = (await page.context().cookies()).find((c) => c.name === "gb_csrf")?.value ?? "";
        const res = await page.request.post("/api/paiement/checkout", { data: { offre: "plus_mensuel", cgv: true }, headers: { "X-CSRF-Token": csrf } });
        const url = ((await res.json()) as { url: string }).url;
        await page.goto(url);
        await page.waitForURL((u) => !u.href.includes("checkout") || u.pathname === "/", { timeout: 30_000 }).catch(() => {});
        await page.waitForTimeout(2000);
        await page.goto("/compte");
        await page.waitForLoadState("networkidle").catch(() => {});
        await shot(page, "compte-abonne", true);
      });
      // the admin
      await tryTo("admin", async () => {
        await page.context().clearCookies();
        await signIn(page, "admin-e2e@exemple.fr");
        await page.goto("/compte");
        await page.waitForLoadState("networkidle").catch(() => {});
        await shot(page, "compte-admin", true);
        await page.goto("/admin");
        await page.waitForLoadState("networkidle").catch(() => {});
        await shot(page, "admin", true);
      });
    });

    test("lesson", async ({ page }) => {
      test.setTimeout(400_000);
      await fakeKeyboard(page);
      await signIn(page);
      await fakeFil(page, { raw: await reservoir(page), practice, stamp: true, holdAfter: "s1" });
      await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
      await tryTo("start", async () => {
        await expect(frame(page)).toBeVisible({ timeout: 60_000 });
        await begin(page);
        await page.waitForTimeout(1500);
        await shot(page, "lecon-depart");
      });
      // before MOB1, upright: « Tourne ton téléphone » covers every moment
      if (await page.getByRole("alertdialog", { name: "Tourne ton téléphone" }).isVisible()) return;
      // MOB2: the next step not written yet: the camera waits on the « Au programme »
      await tryTo("waiting", async () => {
        await expect(page.getByText("Je prépare la suite")).toBeVisible({ timeout: 60_000 });
        await page.waitForTimeout(2500);
        await shot(page, "lecon-attente");
      });
      await page.evaluate(() => (window as unknown as { __filRelease?: () => void }).__filRelease?.());
      await tryTo("figure", async () => {
        await expect(frame(page)).toHaveAttribute("data-step", "s2", { timeout: 20_000 });
        await page.waitForTimeout(2500);
        await shot(page, "lecon-figure");
      });
      await tryTo("question", async () => {
        await expect(frame(page)).toHaveAttribute("data-status", "waiting", { timeout: 60_000 });
        await page.waitForTimeout(1600);
        await shot(page, "lecon-question");
      });
      await tryTo("hint", async () => {
        await bar(page).getByRole("button", { name: "Indice" }).click({ timeout: 3000 });
        await shot(page, "lecon-indice");
      });
      await tryTo("keyboard", async () => {
        await bar(page).locator("input").click({ timeout: 3000 });
        await keyboard(page, d.viewport.height > 500 ? 330 : 200);
        await bar(page).locator("input").fill("augmente");
        await shot(page, "lecon-clavier");
        await keyboard(page, 0);
      });
      await tryTo("remark", async () => {
        await page.locator('[data-action="remark"]').click({ timeout: 3000 });
        await shot(page, "lecon-remarque");
        await page.keyboard.press("Escape");
      });
      await tryTo("programme", async () => {
        await page.getByTestId("step-label").click({ timeout: 3000 });
        await shot(page, "lecon-programme");
        await page.getByTestId("step-label").click({ timeout: 3000 });
      });
      await tryTo("menu", async () => {
        await page.locator('[data-action="more"]').click({ timeout: 3000 });
        await shot(page, "lecon-menu");
      });
      await tryTo("report", async () => {
        await page.locator('[data-action="more-report"]').click({ timeout: 3000 });
        await shot(page, "fenetre-signalement");
        await page.keyboard.press("Escape");
      });
      await tryTo("settings", async () => {
        if (!(await page.getByTestId("more-menu").isVisible())) await page.locator('[data-action="more"]').click({ timeout: 3000 });
        await page.getByTestId("more-menu").getByRole("button", { name: "Réglages" }).click({ timeout: 3000 });
        await shot(page, "lecon-reglages");
        await page.locator(".panel.settings").getByRole("button", { name: "Fermer" }).click({ timeout: 3000 });
      });
      await tryTo("tutor", async () => {
        await page.locator('[data-action="tutor"]').click({ timeout: 3000 });
        await shot(page, "lecon-tuteur");
        await page.keyboard.press("Escape");
      });
      await tryTo("answer", async () => {
        await bar(page).locator("input").fill("augmente");
        await bar(page).locator('[data-action="send"]').click({ timeout: 3000 });
        await page.waitForTimeout(1500);
        await shot(page, "lecon-verdict");
      });
      await tryTo("explain", async () => {
        await expect(frame(page)).toHaveAttribute("data-status", "playing", { timeout: 30_000 });
        await page.locator('[data-action="more"]').click({ timeout: 3000 });
        await page.locator('[data-action="other"]').click({ timeout: 3000 });
        await page.waitForTimeout(1500);
        await shot(page, "lecon-explique");
      });
      await tryTo("end", async () => {
        await expect(frame(page)).toHaveAttribute("data-status", "ended", { timeout: 240_000 });
        await page.waitForTimeout(3000);
        await shot(page, "lecon-fin");
      });
    });
  });
}
