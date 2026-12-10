// SEO1: robots.txt, sitemap.xml, manifest, metadata of the pages, structured data, icons.
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { DEFAULT_GRID } from "@/lib/offers/offers";

import { manifestOf, robotsOf, sitemapOf } from "./routes";
import { DISALLOWED, jsonLd, organizationLd, productLd, PUBLIC_PAGES, SITE_URL, tabTitle } from "./site";

const app = join(__dirname, "..", "..", "app");
const web = join(app, "..", "..");
const read = (p: string) => readFileSync(join(app, p), "utf8");

/** Every page.tsx under app/, as a route (« /lecon/[exemple] »). */
function routes(dir = app, prefix = ""): string[] {
  const out: string[] = [];
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    if (statSync(full).isDirectory()) out.push(...routes(full, `${prefix}/${name}`));
    else if (name === "page.tsx") out.push(prefix || "/");
  }
  return out;
}

const PRIVATE = ["/lecon", "/tableaux", "/compte", "/admin", "/connexion", "/dev"];

describe("SEO1: sitemap and robots", () => {
  it("lists the home page, the offers and the legal pages, never a lesson, a board nor /admin", () => {
    const urls = sitemapOf().map((e) => e.url);
    expect(urls).toEqual(["/", "/offres", "/cgu", "/cgv", "/confidentialite", "/mentions-legales"].map((p) => `${SITE_URL}${p}`));
    for (const u of urls) for (const p of PRIVATE) expect(u.startsWith(`${SITE_URL}${p}`)).toBe(false);
  });

  it("every page of the sitemap exists", () => {
    const all = routes();
    for (const p of PUBLIC_PAGES) expect(all).toContain(p.path);
  });

  it("keeps robots out of the API, /admin and the development pages, and points at the sitemap", () => {
    const r = robotsOf();
    const rules = Array.isArray(r.rules) ? r.rules[0] : r.rules;
    expect(rules.disallow).toEqual(expect.arrayContaining(["/api/", "/admin", "/dev/"]));
    // the lessons stay crawlable: their noindex must be read
    expect(DISALLOWED.some((d) => d.startsWith("/lecon"))).toBe(false);
    expect(r.sitemap).toBe(`${SITE_URL}/sitemap.xml`);
  });

  it("uses griboard.fr by default", () => {
    if (!process.env.NEXT_PUBLIC_SITE_URL) expect(SITE_URL).toBe("https://griboard.fr");
  });
});

describe("SEO1: pages indexed or not", () => {
  it("every page is either public (in the sitemap, with a description) or noindex", () => {
    const publicPaths = PUBLIC_PAGES.map((p) => p.path);
    for (const route of routes()) {
      const file = route === "/" ? "page.tsx" : `${route.slice(1)}/page.tsx`;
      const src = read(file);
      if (publicPaths.includes(route)) {
        expect(src, route).toContain("publicPage(");
        expect(src, route).toContain(`path: "${route}"`);
        continue;
      }
      // a private page: its own metadata, or the layout of its folder
      const top = route.split("/")[1];
      const layout = existsSync(join(app, top, "layout.tsx")) ? read(`${top}/layout.tsx`) : "";
      expect(src.includes("robots: NOINDEX") || layout.includes("robots: NOINDEX"), route).toBe(true);
    }
  });

  it("each page has its own tab title", () => {
    const titles = new Map<string, string>();
    for (const route of routes()) {
      const file = route === "/" ? "page.tsx" : `${route.slice(1)}/page.tsx`;
      const m = read(file).match(/title: "([^"]+)"/);
      if (m) titles.set(route, m[1]);
    }
    expect(titles.get("/tableaux")).toBe("Mes tableaux · Griboard");
    expect(titles.get("/compte")).toBe("Mon compte · Griboard");
    expect(titles.get("/offres")).toBe("Offres et prix · Griboard");
    expect(titles.get("/cgv")).toBe("CGV · Griboard");
  });

  it("names a tab after its board", () => {
    expect(tabTitle("La loi d'Ohm")).toBe("La loi d'Ohm · Griboard");
    expect(tabTitle("  Le  boosting ")).toBe("Le boosting · Griboard");
    expect(tabTitle("")).toBe("Griboard");
  });
});

describe("SEO1: structured data", () => {
  it("Organization", () => {
    const o = organizationLd();
    expect(o["@type"]).toBe("Organization");
    expect(o.url).toBe(`${SITE_URL}/`);
  });

  it("Product: one Offer per line of the grid, the price billed in euros", () => {
    const p = productLd() as { offers: { offers: { name: string; price: string; priceSpecification?: { billingDuration: string } }[]; lowPrice: string; highPrice: string } };
    expect(p.offers.offers).toHaveLength(DEFAULT_GRID.offres.length);
    for (const o of DEFAULT_GRID.offres) {
      const ld = p.offers.offers.find((x) => x.price === (o.facture_cents / 100).toFixed(2) && x.name.startsWith(o.nom));
      expect(ld, o.id).toBeTruthy();
    }
    const annual = DEFAULT_GRID.offres.find((o) => o.mois === 12)!;
    const ld = p.offers.offers.find((x) => x.name === `${annual.nom} annuel`)!;
    expect(ld.priceSpecification?.billingDuration).toBe("P1Y");
    expect(Number(p.offers.lowPrice)).toBe(Math.min(...DEFAULT_GRID.offres.map((o) => o.facture_cents)) / 100);
  });

  it("never closes its script", () => {
    expect(jsonLd({ a: "</script><b>" })).not.toContain("<");
  });
});

describe("SEO1: icons and manifest", () => {
  it("has the whole set, made by scripts/images-site.mjs", () => {
    for (const f of ["src/app/favicon.ico", "src/app/icon.svg", "src/app/apple-icon.png", "public/icon-192.png", "public/icon-512.png", "public/icon-maskable-512.png", "src/app/opengraph-image.png", "src/app/opengraph-image.alt.txt"]) {
      expect(existsSync(join(web, f)), f).toBe(true);
    }
    const png = (f: string) => {
      const b = readFileSync(join(web, f));
      return [b.readUInt32BE(16), b.readUInt32BE(20)];
    };
    expect(png("src/app/apple-icon.png")).toEqual([180, 180]);
    expect(png("public/icon-192.png")).toEqual([192, 192]);
    expect(png("public/icon-512.png")).toEqual([512, 512]);
    expect(png("src/app/opengraph-image.png")).toEqual([1200, 630]);
    const ico = readFileSync(join(web, "src/app/favicon.ico"));
    expect(ico.readUInt16LE(2)).toBe(1);
    const sizes = Array.from({ length: ico.readUInt16LE(4) }, (_, i) => ico.readUInt8(6 + 16 * i));
    expect(sizes).toEqual(expect.arrayContaining([16, 32]));
  });

  it("names the site, its colour and its icons", () => {
    const m = manifestOf();
    expect(m.name).toBe("Griboard");
    expect(m.theme_color).toBe("#0E8C96");
    expect(m.start_url).toBe("/");
    for (const i of m.icons ?? []) expect(existsSync(join(web, "public", i.src))).toBe(true);
  });
});
