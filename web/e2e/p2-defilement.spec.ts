// P2: no useless scrolling. Each public and signed-in page, in 1440×900, 768×1024 and 390×844,
// fails when: the page scrolls sideways; an element shows a scroll bar while its content fits
// (`overflow: scroll` forced, or `auto` with 2 px or less to scroll); the page scrolls down
// although everything could fit (the lowest content is on screen: a fixed height or a margin).
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { begin, fakeFil, reservoir } from "./fil-fake";

const SIZES = [
  { width: 1440, height: 900 },
  { width: 768, height: 1024 },
  { width: 390, height: 844 },
];
const PUBLIC = ["/", "/offres", "/connexion", "/mentions-legales", "/cgu", "/cgv", "/confidentialite"];
const SIGNED = ["/compte", "/tableaux", "/examen"];

interface Problem {
  kind: string;
  what: string;
}

/** What scrolls for nothing on the page shown. */
async function problems(page: Page): Promise<Problem[]> {
  return page.evaluate(() => {
    const out: { kind: string; what: string }[] = [];
    const name = (el: Element) => {
      const id = el.id ? `#${el.id}` : "";
      const cls = typeof el.className === "string" && el.className.trim() ? `.${el.className.trim().split(/\s+/).slice(0, 2).join(".")}` : "";
      const t = el.getAttribute("data-testid");
      return `${el.tagName.toLowerCase()}${id}${cls}${t ? `[${t}]` : ""}`;
    };
    const root = document.scrollingElement ?? document.documentElement;
    const vh = window.innerHeight;
    if (root.scrollWidth > root.clientWidth + 1) {
      // the widest culprit, to say where it comes from
      let worst = "";
      let right = root.clientWidth + 1;
      for (const el of Array.from(document.body.querySelectorAll("*"))) {
        const r = el.getBoundingClientRect();
        if (r.width > 0 && r.right > right) {
          right = r.right;
          worst = name(el);
        }
      }
      out.push({ kind: "horizontal", what: `${root.scrollWidth} > ${root.clientWidth} (${worst})` });
    }
    for (const el of Array.from(document.querySelectorAll("*"))) {
      if (el === root || el === document.body) continue;
      const cs = getComputedStyle(el);
      if (cs.display === "none" || cs.visibility === "hidden") continue;
      const h = el as HTMLElement;
      if (h.clientHeight === 0 && h.clientWidth === 0) continue;
      for (const axis of ["y", "x"] as const) {
        const ov = axis === "y" ? cs.overflowY : cs.overflowX;
        const extra = axis === "y" ? h.scrollHeight - h.clientHeight : h.scrollWidth - h.clientWidth;
        // a bar is drawn only when the element is a real box (a textarea counts too)
        const bar = axis === "y" ? h.offsetWidth - h.clientWidth - parseFloat(cs.borderLeftWidth) - parseFloat(cs.borderRightWidth) : h.offsetHeight - h.clientHeight - parseFloat(cs.borderTopWidth) - parseFloat(cs.borderBottomWidth);
        if (ov === "scroll" && extra <= 2) out.push({ kind: `scroll-${axis}`, what: `${name(el)} (overflow: scroll, ${extra} px)` });
        else if (ov === "auto" && extra > 0 && extra <= 2 && bar > 0) out.push({ kind: `auto-${axis}`, what: `${name(el)} (${extra} px to scroll)` });
      }
    }
    if (root.scrollHeight > vh + 2) {
      // the lowest piece of content (text, image, control): on screen = the scroll shows nothing
      let lowest = 0;
      const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
      const range = document.createRange();
      for (let n = walker.nextNode(); n; n = walker.nextNode()) {
        if (!n.textContent?.trim()) continue;
        const parent = n.parentElement;
        if (!parent || parent.closest("script, style, noscript, [hidden], [aria-hidden='true']")) continue;
        range.selectNodeContents(n);
        for (const r of Array.from(range.getClientRects())) if (r.width > 0 && r.height > 0) lowest = Math.max(lowest, r.bottom + window.scrollY);
      }
      for (const el of Array.from(document.body.querySelectorAll("img, svg, button, input, textarea, select, video, canvas, a"))) {
        const r = el.getBoundingClientRect();
        const cs = getComputedStyle(el);
        if (r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && cs.opacity !== "0") lowest = Math.max(lowest, r.bottom + window.scrollY);
      }
      if (lowest > 0 && lowest + 1 < vh) out.push({ kind: "vertical", what: `the page is ${root.scrollHeight} px high, its content ends at ${Math.round(lowest)} px (screen ${vh} px)` });
      // a minimum height: without any, would it fit?
      const style = document.createElement("style");
      style.textContent = "* { min-height: 0 !important; }";
      document.head.appendChild(style);
      const fits = root.scrollHeight <= vh + 2;
      style.remove();
      if (fits) out.push({ kind: "vertical", what: `the page is ${root.scrollHeight} px high only because of a minimum height (screen ${vh} px)` });
    }
    return out;
  });
}

async function check(page: Page, label: string) {
  await page.waitForLoadState("networkidle").catch(() => {});
  await page.waitForTimeout(400); // the fonts and the grid of the API
  const found = await problems(page);
  expect(found, `${label}: ${found.map((p) => `${p.kind} ${p.what}`).join(" | ")}`).toEqual([]);
}

for (const size of SIZES) {
  test.describe(`${size.width}×${size.height}`, () => {
    test.use({ viewport: size });

    test("public pages", async ({ page }) => {
      for (const path of PUBLIC) {
        await page.goto(path);
        await check(page, `${path} ${size.width}`);
      }
    });

    test("signed-in pages", async ({ page }) => {
      await signIn(page);
      for (const path of SIGNED) {
        await page.goto(path);
        await check(page, `${path} ${size.width}`);
      }
    });

    test("the lesson screen (fake server)", async ({ page }) => {
      const raw = await reservoir(page);
      await fakeFil(page, { raw });
      await page.goto("/lecon/nouvelle?enonce=" + encodeURIComponent("Un réservoir conique se remplit…") + "&vitesse=10");
      await expect(page.locator(".lesson-frame")).toBeVisible({ timeout: 60_000 });
      await begin(page);
      await page.waitForTimeout(1500);
      await check(page, `lesson ${size.width}`);
    });
  });
}
