// S09: a photo or PDF of the exercise, through the real API (simulated model: LLM_PROVIDER=simule
// in playwright.config.ts, nothing paid). The files are made by the test: a PNG drawn on a
// canvas, small PDFs written by hand. Never a real student's copy.
import { expect, test, type Page } from "@playwright/test";

import { begin } from "./fil-fake";

test.use({ viewport: { width: 1280, height: 720 } });

/** A PNG with a line of text, drawn in the browser. */
async function pngWithText(page: Page, text: string): Promise<Buffer> {
  const url = await page.evaluate((text) => {
    const canvas = document.createElement("canvas");
    canvas.width = 800;
    canvas.height = 300;
    const ctx = canvas.getContext("2d")!;
    ctx.fillStyle = "white";
    ctx.fillRect(0, 0, 800, 300);
    ctx.fillStyle = "black";
    ctx.font = "28px sans-serif";
    ctx.fillText(text, 20, 60);
    return canvas.toDataURL("image/png");
  }, text);
  return Buffer.from(url.split(",")[1], "base64");
}

const LONG = Array(6).fill("Une voiture roule à vitesse constante sur une route droite.").join(" ");

/** A minimal PDF, one page of Helvetica text per item (lines split on "\n"). */
function pdfWithText(pages: string[]): Buffer {
  const objs: string[] = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    `<< /Type /Pages /Kids [${pages.map((_, i) => `${4 + 2 * i} 0 R`).join(" ")}] /Count ${pages.length} >>`,
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
  ];
  pages.forEach((text, i) => {
    const stream = text.split("\n").map((line, k) => `BT /F1 12 Tf 50 ${780 - 16 * k} Td (${line}) Tj ET`).join("\n");
    objs.push(`<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R >> >> /Contents ${5 + 2 * i} 0 R >>`);
    objs.push(`<< /Length ${Buffer.byteLength(stream, "latin1")} >>\nstream\n${stream}\nendstream`);
  });
  let out = "%PDF-1.4\n";
  const offsets: number[] = [];
  objs.forEach((body, i) => {
    offsets.push(Buffer.byteLength(out, "latin1"));
    out += `${i + 1} 0 obj\n${body}\nendobj\n`;
  });
  const xref = Buffer.byteLength(out, "latin1");
  out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n`;
  for (const off of offsets) out += `${String(off).padStart(10, "0")} 00000 n \n`;
  out += `trailer << /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF`;
  return Buffer.from(out, "latin1");
}

async function send(page: Page, name: string, mimeType: string, buffer: Buffer) {
  await page.locator('[data-action="file-pick"]').setInputFiles({ name, mimeType, buffer });
  await expect(page.getByTestId("file-name")).toContainText(name);
  await page.locator('[data-action="live-start"]').click();
}

test("a photo: straight to the board, the title read in the top pill, the thumbnail on demand", async ({ page }) => {
  await page.goto("/lecon/nouvelle");
  const png = await pngWithText(page, "Exercice : une voiture roule à 90 km/h.");
  await expect(page.locator('textarea[name="enonce"]')).toHaveAttribute("required", "");
  await page.locator('[data-action="file-pick"]').setInputFiles({ name: "photo.png", mimeType: "image/png", buffer: png });
  await expect(page.locator('textarea[name="enonce"]')).not.toHaveAttribute("required", "");
  await page.locator('[data-action="live-start"]').click();
  await expect(page).toHaveURL(/lecture=/);
  await begin(page);
  await expect(page.locator(".lesson-title").first()).toBeVisible({ timeout: 60_000 });
  const card = page.getByTestId("source-card");
  await expect(card).toBeVisible({ timeout: 30_000 });
  await card.locator('[data-action="source-toggle"]').click();
  const img = card.locator("img");
  await expect(img).toBeVisible();
  expect(await img.evaluate((el: HTMLImageElement) => el.naturalWidth)).toBeGreaterThan(100);
  await page.screenshot({ path: "e2e/captures/entree-photo.png" });
});

test("two exercises: a card to choose one, then the lesson of that exercise", async ({ page }) => {
  await page.goto("/lecon/nouvelle");
  const pdf = pdfWithText([`Exercice 1\n${LONG}\nCalcule la distance en 2 heures.`, `Exercice 2\n${LONG}\nCalcule le temps pour 300 km.`]);
  await send(page, "td.pdf", "application/pdf", pdf);
  await begin(page);
  const choice = page.getByTestId("exercise-choice");
  await expect(choice).toBeVisible({ timeout: 60_000 });
  await expect(choice.locator("li")).toHaveCount(2);
  await choice.getByText("Exercice 2", { exact: true }).click();
  await choice.locator('[data-action="pick-exercise"]').click();
  await expect(page).toHaveURL(/exercice=1/);
  await begin(page);
  await expect(page.getByTestId("exercise-choice")).toHaveCount(0);
  await expect(page.getByTestId("source-card")).toBeVisible({ timeout: 60_000 });
  const id = new URL(page.url()).searchParams.get("session");
  expect(id).toBeTruthy();
  const state = await (await page.request.get(`http://localhost:8000/generation/fil/${id}`)).json();
  expect(state.source.title).toBe("Exercice 2");
  expect(state.statement).toContain("300 km");
});

test("a PDF too long: the student is asked for the pages, then it goes", async ({ page }) => {
  await page.goto("/lecon/nouvelle");
  await send(page, "cours.pdf", "application/pdf", pdfWithText(Array(12).fill(LONG)));
  await expect(page.getByTestId("file-error")).toContainText("Choisis les pages");
  await page.getByTestId("file-pages").fill("2-3");
  await page.locator('[data-action="live-start"]').click();
  await expect(page).toHaveURL(/lecture=/, { timeout: 30_000 });
});

test("a file that is not a photo nor a PDF is refused in the form", async ({ page }) => {
  await page.goto("/lecon/nouvelle");
  await send(page, "notes.docx", "application/octet-stream", Buffer.from("PK\u0003\u0004 a word file"));
  await expect(page.getByTestId("file-error")).toContainText("Format non pris en charge");
  await expect(page).not.toHaveURL(/lecture=/);
});
