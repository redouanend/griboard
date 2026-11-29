// Visual comparison (S05b): captures of the three examples at key instants, light and dark,
// default font, set side by side with the reference images of docs/design/references/.
// Files: e2e/captures/comparaison-*.png (ignored by git). Nothing asserted but "no box issue".
import { readFileSync } from "node:fs";
import path from "node:path";

import { expect, test, type Page } from "@playwright/test";

type Seg = { step: string; kind: string; index: number; start: number; dur: number };
type Hook = { seekTime: (t: number) => void; segments: () => Seg[] };

const REFS = path.join(__dirname, "..", "..", "docs", "design", "references");
// key instants: end of a segment (step id, beat index), where the scene is the richest
const KEYS: Record<string, { ref: string | null; at: [string, number][] }> = {
  cone: { ref: "reference-cone.png", at: [["s2", 3], ["s7", 1]] },
  pont: { ref: "reference-pont.png", at: [["s3", 3], ["s6", 1]] },
  gradient: { ref: null, at: [["s3", 1], ["s8", 1]] },
};

async function capture(page: Page, example: string, theme: string, step: string, beat: number): Promise<Buffer> {
  const segs = await page.evaluate(() => (window as unknown as { __player: Hook }).__player.segments());
  const seg = segs.find((s) => s.step === step && s.index === beat) ?? segs[segs.length - 1];
  const t = Number((seg.start + seg.dur - 0.05).toFixed(3));
  await page.evaluate((time) => (window as unknown as { __player: Hook }).__player.seekTime(time), t);
  await expect(page.locator(".player")).toHaveAttribute("data-time", t.toFixed(3));
  await page.waitForTimeout(400);
  return page.locator(".player svg.board").screenshot({ path: `e2e/captures/${example}-${theme}-${step}.png` });
}

for (const [example, key] of Object.entries(KEYS)) {
  test(`comparaison ${example}`, async ({ page, browser }) => {
    const shots: { label: string; png: Buffer }[] = [];
    for (const theme of ["clair", "sombre"]) {
      await page.goto(`/dev/lecteur?exemple=${example}&vitesse=1&theme=${theme}`);
      await expect(page.locator(".player")).toBeVisible({ timeout: 60_000 });
      await page.waitForFunction(() => !!(window as unknown as { __player?: Hook }).__player?.segments().length);
      for (const [step, beat] of key.at) shots.push({ label: `${theme} · ${step}`, png: await capture(page, example, theme, step, beat) });
      const bad = await page.locator('.issues li[data-issue="overflow"], .issues li[data-issue="overlap"]').allInnerTexts();
      expect(bad, bad.join("\n")).toEqual([]);
    }
    const img = (b: Buffer) => `data:image/png;base64,${b.toString("base64")}`;
    const ref = key.ref ? `<figure><img src="${img(readFileSync(path.join(REFS, key.ref)))}" style="height:900px"><figcaption>référence</figcaption></figure>` : "";
    const grid = shots.map((s) => `<figure><img src="${img(s.png)}" style="width:800px"><figcaption>${s.label}</figcaption></figure>`).join("");
    const sheet = await browser.newPage({ viewport: { width: 2200, height: 1000 } });
    await sheet.setContent(
      `<body style="margin:0;background:#ddd;font:20px system-ui;display:flex;gap:12px;align-items:flex-start">${ref}<div style="display:grid;grid-template-columns:800px 800px;gap:12px">${grid}</div></body>`,
    );
    await sheet.waitForTimeout(300);
    await sheet.screenshot({ path: `e2e/captures/comparaison-${example}.png`, fullPage: true });
    await sheet.close();
  });
}
