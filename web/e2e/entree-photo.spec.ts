// S09 / S10: a photo, PDF, Word, slides, text or link, through the real API (simulated model: LLM_PROVIDER=simule
// in playwright.config.ts, nothing paid). The files are made by the test: a PNG drawn on a
// canvas, small PDFs written by hand. Never a real student's copy.
import { expect, test, type Page } from "@playwright/test";

import { signIn } from "./compte";
import { dropOn } from "./drop";
import { begin } from "./fil-fake";

test.use({ viewport: { width: 1280, height: 720 } });
// B0e: real (simulated) starts: an account from the first click
test.beforeEach(async ({ page }) => {
  await signIn(page);
});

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
  // D1: the card comes before any lesson (no « Commencer » of a lesson, one POST /generation/fil)
  const starts: string[] = [];
  page.on("request", (r) => r.method() === "POST" && r.url().includes("/generation/fil") && !r.url().includes("/fil/") && starts.push(r.url()));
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
  const state = await (await page.request.get(`http://localhost:${process.env.PW_API_PORT ?? 8000}/generation/fil/${id}`)).json();
  expect(state.source.title).toBe("Exercice 2");
  expect(starts).toHaveLength(1); // D1: one lesson, after the choice
  expect(state.hello).toBe("Parfait, on attaque l'exercice 2 !"); // D1: its number in the document
  expect(state.statement).toContain("300 km");
});

test("a PDF too long: the student is asked for the pages, then it goes", async ({ page }) => {
  await page.goto("/lecon/nouvelle");
  await send(page, "cours.pdf", "application/pdf", pdfWithText(Array(41).fill(LONG))); // S13k: up to 40 pages read whole; beyond, the student chooses
  await expect(page.getByTestId("file-error")).toContainText("Dis-moi quelles pages lire");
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

test("A3: dropped anywhere on the home page, a file goes as with « Fichier » (same refusal, same reading)", async ({ page }) => {
  await page.goto("/");
  const title = page.getByTestId("home-title");
  // refused: the same message as through the button
  // dropped again until the page is hydrated (a drop before it is lost: flaky on a busy runner)
  await expect(async () => {
    await dropOn(page, title, { name: "notes.docx", mimeType: "application/octet-stream", buffer: Buffer.from("PK\u0003\u0004 a word file") });
    await expect(page.getByTestId("home-file")).toContainText("notes.docx", { timeout: 1000 });
  }).toPass({ timeout: 15_000 });
  await page.locator('[data-action="home-start"]').click();
  await expect(page.getByTestId("home-error")).toContainText("Format non pris en charge");
  await expect(page).not.toHaveURL(/lecture=/);
  // a photo dropped next: it replaces the refused file, the error goes, the lesson reads it
  const png = await pngWithText(page, "Calculer 2 + 3");
  await dropOn(page, title, { name: "photo.png", mimeType: "image/png", buffer: png });
  await expect(page.getByTestId("home-file")).toContainText("photo.png");
  await expect(page.getByTestId("home-error")).toHaveCount(0);
  await page.locator('[data-action="home-start"]').click();
  await expect(page).toHaveURL(/lecture=/, { timeout: 30_000 });
});

// --- S10: Word, slides, text, links -------------------------------------------------------

test("a text file: the button is « Fichier », the lesson shows the document name", async ({ page }) => {
  await page.goto("/lecon/nouvelle");
  await expect(page.locator("label.text-btn").first()).toHaveText(/^Fichier/);
  await send(page, "exercice.md", "text/markdown", Buffer.from(`# Exercice\n\n${LONG}\nCalcule la distance en 2 heures.`));
  await expect(page).toHaveURL(/lecture=/, { timeout: 30_000 });
  await begin(page);
  const card = page.getByTestId("source-card");
  await expect(card).toBeVisible({ timeout: 60_000 });
  await card.locator('[data-action="source-toggle"]').click();
  await expect(card.getByTestId("source-doc")).toContainText("exercice.md");
});

test("a link to a private address is refused, the pasted text goes", async ({ page }) => {
  await page.goto("/lecon/nouvelle");
  await page.getByTestId("link").fill("http://127.0.0.1:8000/entree/x");
  await page.locator('[data-action="live-start"]').click();
  await expect(page.getByTestId("file-error")).toContainText("pas une page publique");
  await expect(page.getByTestId("paste-text")).toBeVisible();
  await page.getByTestId("paste-text").fill(`Exercice 1\n${LONG}\nCalcule la distance en 2 heures.`);
  await page.locator('[data-action="live-start"]').click();
  await expect(page).toHaveURL(/lecture=/, { timeout: 30_000 });
});

test("a YouTube link: the counted time before launching, an extract when long, the transcription as fallback", async ({ page }) => {
  // the video metadata and Gemini are outside: answered here (nothing leaves the machine)
  let long = false;
  await page.route("**/api/entree/lien/info", (route) => route.fulfill({
    json: long
      ? { id: "aaaaaaaaaaa", url: "https://www.youtube.com/watch?v=aaaaaaaaaaa", title: "Cours long", duration_s: 7200, cached: false, counted_minutes: 0, needs_extract: true }
      : { id: "dQw4w9WgXcQ", url: "https://www.youtube.com/watch?v=dQw4w9WgXcQ", title: "La dérivée", duration_s: 1200, cached: false, counted_minutes: 5, needs_extract: false, kind: "youtube" },
  }));
  await page.route("**/api/entree/lien", (route) => route.fulfill({
    status: 422,
    json: { detail: { code: "lecture", message: "Je n'ai pas pu regarder cette vidéo (privée, non répertoriée ou refusée). Colle la transcription de la vidéo ci-dessous." } },
  }));
  await page.goto("/lecon/nouvelle");
  await page.getByTestId("link").fill("https://youtu.be/dQw4w9WgXcQ");
  await expect(page.getByTestId("video-count")).toHaveText("Cette vidéo comptera 5 min de ton temps.");
  await expect(page.getByTestId("link-info")).toContainText("La dérivée (20:00)");
  long = true;
  await page.getByTestId("link").fill("https://youtu.be/aaaaaaaaaaa");
  await expect(page.getByTestId("video-start")).toBeVisible();
  await expect(page.locator('[data-action="live-start"]')).toBeDisabled();
  await page.getByTestId("video-start").fill("10:00");
  await page.getByTestId("video-end").fill("40:00");
  await page.locator('[data-action="live-start"]').click();
  await expect(page.getByTestId("file-error")).toContainText("Colle la transcription");
  await page.getByTestId("paste-text").fill(`Exercice 1\n${LONG}\nCalcule la distance en 2 heures.`);
  await page.locator('[data-action="live-start"]').click();
  await expect(page).toHaveURL(/lecture=/, { timeout: 30_000 });
});

test("any link: a video file counts its flat time, a PDF counts nothing (S10b)", async ({ page }) => {
  // what the server recognised is answered here (nothing leaves the machine)
  await page.route("**/api/entree/lien/info", async (route) => {
    const lien = JSON.parse(route.request().postData() || "{}").lien as string;
    const base = { id: "", url: lien, duration_s: null, cached: false, needs_extract: false };
    await route.fulfill({
      json: lien.endsWith(".mp4")
        ? { ...base, title: "derivee.mp4", counted_minutes: 5, kind: "video" }
        : { ...base, title: "td.pdf", counted_minutes: 0, kind: "document" },
    });
  });
  await page.goto("/lecon/nouvelle");
  await page.getByTestId("link").fill("https://cours.example/derivee.mp4");
  await expect(page.getByTestId("link-info")).toContainText("🎬 Fichier vidéo : derivee.mp4");
  await expect(page.getByTestId("video-count")).toHaveText("Cette vidéo comptera 5 min de ton temps.");
  await page.getByTestId("link").fill("https://cours.example/td.pdf");
  await expect(page.getByTestId("link-info")).toContainText("📄 Document : td.pdf");
  await expect(page.getByTestId("video-count")).toHaveCount(0);
  await expect(page.locator('[data-action="live-start"]')).toBeEnabled();
});
