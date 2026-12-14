// S11: blind listening page /dev/voix. The samples come from the API in simulated mode
// (`cli voix echantillons --simule` folder): the list, the audio files and the key are served
// by fake routes here, so the test needs no generated folder.
import { expect, test } from "@playwright/test";

function wav(seconds: number): Buffer {
  const rate = 8000;
  const pcm = Buffer.alloc(rate * seconds * 2);
  const h = Buffer.alloc(44);
  h.write("RIFF", 0);
  h.writeUInt32LE(36 + pcm.length, 4);
  h.write("WAVEfmt ", 8);
  h.writeUInt32LE(16, 16);
  h.writeUInt16LE(1, 20);
  h.writeUInt16LE(1, 22);
  h.writeUInt32LE(rate, 24);
  h.writeUInt32LE(rate * 2, 28);
  h.writeUInt16LE(2, 32);
  h.writeUInt16LE(16, 34);
  h.write("data", 36);
  h.writeUInt32LE(pcm.length, 40);
  return Buffer.concat([h, pcm]);
}

const samples = [
  { code: "0a0a0a", fichier: "0a0a0a.wav", serie: "phrases", phrase: "calcul", texte: "dh sur dt vaut…" },
  { code: "1b1b1b", fichier: "1b1b1b.wav", serie: "phrases", phrase: "calcul", texte: "dh sur dt vaut…" },
  { code: "2c2c2c", fichier: "2c2c2c.wav", serie: "lecon-reservoir", phrase: "reservoir", texte: "On remplit…" },
  { code: "3d3d3d", fichier: "3d3d3d.wav", serie: "libres", phrase: "formule", texte: "U indice p moins 3x au carré." },
  { code: "4e4e4e", fichier: "4e4e4e.mp3", serie: "lecon-2", phrase: "reservoir", texte: "On remplit d'eau un réservoir…" },
  { code: "5f5f5f", fichier: "5f5f5f.mp3", serie: "lecon-2", phrase: "reservoir", texte: "On remplit d'eau un réservoir…" },
  { code: "6a6a6a", fichier: "6a6a6a.mp3", serie: "tuteurs-inworld", phrase: "reservoir", texte: "Le robinet verse un demi mètre cube par minute…" },
  { code: "7b7b7b", fichier: "7b7b7b.mp3", serie: "tuteurs-inworld", phrase: "reservoir", texte: "Le robinet verse un demi mètre cube par minute…" },
  { code: "8c8c8c", fichier: "8c8c8c.wav", serie: "tuteurs-2", phrase: "reservoir", texte: "Le robinet verse… Oh là là… attends, tu es sûr de toi ?" },
  { code: "9d9d9d", fichier: "9d9d9d.mp3", serie: "tuteurs-2", phrase: "reservoir", texte: "Le robinet verse… Oh là là… attends, tu es sûr de toi ?" },
];
const entry = (voix: string, libelle: string) => ({ voix, libelle, fournisseur: "x", modele: "m", timbre: "grave", duree_s: 1, cout_usd: 0, mots_horodates: 0 });
const key = {
  simule: true,
  echantillons: {
    "0a0a0a": entry("a", "Voix A"), "1b1b1b": entry("b", "Voix B"), "2c2c2c": entry("a", "Voix A"),
    "4e4e4e": { ...entry("speechify-romain", "Speechify Simba 3.5, Romain"), mots_horodates: 400, horodatage: "natif", prix: "15 $ / million de caractères", cout_par_min_usd: 0.016, premier_son_s: 1.2, attente_mediane_s: 0.9 },
    "5f5f5f": { ...entry("voxtral-marie", "Mistral Voxtral TTS 3, Marie"), horodatage: "estimé", prix: "13 $ / million de caractères", cout_par_min_usd: 0.0139, premier_son_s: 0.8, attente_mediane_s: 0.7 },
    "6a6a6a": { ...entry("inworld15-mini-etienne", "Inworld TTS-1.5 Mini, Étienne"), mots_horodates: 150, horodatage: "natif", prix: "15 $ / million de caractères", cout_par_min_usd: 0.0153, premier_son_s: 0.83, attente_mediane_s: 0.7 },
    "7b7b7b": { ...entry("inworld2-flash-mercedes", "Inworld TTS-2 Flash, Mercedes"), timbre: "aigue", mots_horodates: 150, horodatage: "natif", prix: "15 $ / million de caractères", cout_par_min_usd: 0.0151, premier_son_s: 0.61, attente_mediane_s: 0.5 },
    "8c8c8c": { ...entry("gemini-lite-tuteur-sulafat", "Gemini 3.8 Flash-Lite TTS, Sulafat (Warm), ton tuteur"), fournisseur: "gemini", timbre: "aigue", horodatage: "estimé", prix: "0.5 $ / 6 $ par million de tokens (≈ 0.0090 $ / min de parole)", cout_par_min_usd: 0.0091, premier_son_s: 2.4, attente_mediane_s: 2.1, reaction_premier_son_s: 1.3, reaction_premier_son_max_s: 1.9 },
    "9d9d9d": { ...entry("inworld2-flash-mercedes", "Inworld TTS-2 Flash, Mercedes"), timbre: "aigue", mots_horodates: 150, horodatage: "natif", prix: "15 $ / million de caractères", cout_par_min_usd: 0.0151, premier_son_s: 0.61, attente_mediane_s: 0.5 },
    "3d3d3d": { ...entry("p", "Pocket TTS, Voix P"), fournisseur: "pocket", mots_horodates: 6, horodatage: "estimé", prix: "0 $ (calcul local)", calcul_par_s: 0.31 },
  },
};

test("samples are rated blind, kept, exported and revealed", async ({ page }) => {
  await page.route("**/api/voix/echantillons?simule=1", (r) => r.fulfill({ json: { echantillons: samples } }));
  await page.route("**/api/voix/cle?simule=1", (r) => r.fulfill({ json: key }));
  await page.route("**/api/voix/audio/**", (r) => r.fulfill({ body: wav(1), contentType: "audio/wav" }));
  await page.goto("/dev/voix?simule=1");

  const rows = page.getByTestId("sample");
  await expect(rows).toHaveCount(2); // series "phrases" first
  await expect(page.getByText("Voix A")).toHaveCount(0); // blind
  await expect(rows.first().locator("audio")).toHaveAttribute("src", "/api/voix/audio/0a0a0a.wav?simule=1");

  for (const [label, v] of [["Naturel", "5"], ["Prononciation", "4"], ["Envie d'écouter 5 min", "3"]]) {
    await page.getByLabel(`${label} 0a0a0a`).selectOption(v);
  }
  await page.getByLabel("Naturel 1b1b1b").selectOption("2");
  await expect(page.getByTestId("progress")).toHaveText("1 / 2 notés");

  // kept in the browser
  await page.reload();
  await expect(page.getByLabel("Naturel 0a0a0a")).toHaveValue("5");

  const download = page.waitForEvent("download");
  await page.getByRole("button", { name: "Exporter les notes (JSON)" }).click();
  const file = await (await download).path();
  const exported = JSON.parse((await import("node:fs")).readFileSync(file, "utf-8"));
  expect(exported.notes).toEqual([
    { code: "0a0a0a", serie: "phrases", phrase: "calcul", naturel: 5, prononciation: 4, envie: 3 },
    { code: "1b1b1b", serie: "phrases", phrase: "calcul", naturel: 2 },
  ]);

  await page.getByRole("button", { name: "Révéler" }).click();
  await expect(page.getByTestId("revealed")).toHaveCount(2);
  const ranking = page.getByTestId("ranking").locator("tbody tr");
  await expect(ranking).toHaveCount(2);
  await expect(ranking.first()).toContainText("Voix A");
  await expect(ranking.first()).toContainText("4.00");

  await page.getByLabel("Série").selectOption("lecon-reservoir");
  await expect(rows).toHaveCount(1);

  // SV1: the open-source voices, 0 $, compute time per second of audio, estimated timings
  await page.getByLabel("Série").selectOption("libres");
  await expect(rows).toHaveCount(1);
  await expect(page.getByTestId("revealed")).toContainText("Pocket TTS, Voix P");
  await expect(page.getByTestId("revealed")).toContainText("mots horodatés (estimés)");
  await expect(page.getByTestId("revealed")).toContainText("0 $ (calcul local) · 0,31 s de calcul par s de son");
});

test("SV2: the series « lecon-2 » is listed, rated on its own notes, and shows its cost after « Révéler »", async ({ page }) => {
  await page.route("**/api/voix/echantillons?simule=1", (r) => r.fulfill({ json: { echantillons: samples } }));
  await page.route("**/api/voix/cle?simule=1", (r) => r.fulfill({ json: key }));
  await page.route("**/api/voix/audio/**", (r) => r.fulfill({ body: wav(1), contentType: "audio/wav" }));
  await page.goto("/dev/voix?simule=1");

  const series = page.getByLabel("Série");
  await expect(series.locator("option", { hasText: "lecon-2" })).toHaveCount(1);
  await series.selectOption("lecon-2");
  const rows = page.getByTestId("sample");
  await expect(rows).toHaveCount(2);
  await expect(page.getByText("Voxtral")).toHaveCount(0); // blind
  await expect(page.getByTestId("consigne")).toContainText("maths bien lues");
  await expect(page.getByLabel("Prononciation 4e4e4e")).toHaveCount(0);

  for (const [label, v] of [["Naturel", "5"], ["Clarté", "4"], ["Maths bien lues", "3"]]) {
    await page.getByLabel(`${label} 4e4e4e`).selectOption(v);
  }
  await expect(page.getByTestId("progress")).toHaveText("1 / 2 notés");

  await page.getByRole("button", { name: "Révéler" }).click();
  const revealed = page.getByTestId("revealed");
  await expect(revealed).toHaveCount(2);
  await expect(revealed.filter({ hasText: "Romain" })).toContainText("0,0160 $ / min de parole · premier son 1,20 s");
  await expect(revealed.filter({ hasText: "Voxtral" })).toContainText("mots horodatés (estimés)");
  const ranking = page.getByTestId("ranking");
  await expect(ranking.locator("thead")).toContainText("Maths bien lues");
  await expect(ranking.locator("tbody tr").first()).toContainText("4.00");
});

test("SV3: the series « tuteurs-inworld » is listed, rated like « lecon-2 », and shows the model and cost after « Révéler »", async ({ page }) => {
  await page.route("**/api/voix/echantillons?simule=1", (r) => r.fulfill({ json: { echantillons: samples } }));
  await page.route("**/api/voix/cle?simule=1", (r) => r.fulfill({ json: key }));
  await page.route("**/api/voix/audio/**", (r) => r.fulfill({ body: wav(1), contentType: "audio/wav" }));
  await page.goto("/dev/voix?simule=1");

  const series = page.getByLabel("Série");
  await expect(series.locator("option", { hasText: "tuteurs-inworld" })).toHaveCount(1);
  await series.selectOption("tuteurs-inworld");
  const rows = page.getByTestId("sample");
  await expect(rows).toHaveCount(2);
  await expect(page.getByText("Mercedes")).toHaveCount(0); // blind
  await expect(page.getByTestId("consigne")).toContainText("tuteurs sur Inworld");
  for (const [label, v] of [["Naturel", "4"], ["Clarté", "5"], ["Maths bien lues", "5"]]) {
    await page.getByLabel(`${label} 7b7b7b`).selectOption(v);
  }
  await expect(page.getByTestId("progress")).toHaveText("1 / 2 notés");

  await page.getByRole("button", { name: "Révéler" }).click();
  const revealed = page.getByTestId("revealed");
  await expect(revealed).toHaveCount(2);
  await expect(revealed.filter({ hasText: "TTS-2 Flash, Mercedes" })).toContainText("0,0151 $ / min de parole · premier son 0,61 s");
  await expect(revealed.filter({ hasText: "TTS-1.5 Mini, Étienne" })).toContainText("15 $ / million de caractères");
});

test("SV4: the series « tuteurs-2 » is listed, rated with a note for the reactions, and shows the Gemini Flash-Lite price after « Révéler »", async ({ page }) => {
  await page.route("**/api/voix/echantillons?simule=1", (r) => r.fulfill({ json: { echantillons: samples } }));
  await page.route("**/api/voix/cle?simule=1", (r) => r.fulfill({ json: key }));
  await page.route("**/api/voix/audio/**", (r) => r.fulfill({ body: wav(1), contentType: "audio/wav" }));
  await page.goto("/dev/voix?simule=1");

  const series = page.getByLabel("Série");
  await expect(series.locator("option", { hasText: "tuteurs-2" })).toHaveCount(1);
  await series.selectOption("tuteurs-2");
  await expect(page.getByTestId("sample")).toHaveCount(2);
  await expect(page.getByText("Sulafat")).toHaveCount(0); // blind
  await expect(page.getByTestId("consigne")).toContainText("globules rouges");
  for (const [label, v] of [["Naturel", "5"], ["Clarté", "4"], ["Maths bien lues", "4"]]) {
    await page.getByLabel(`${label} 8c8c8c`).selectOption(v);
  }
  await expect(page.getByTestId("progress")).toHaveText("0 / 2 notés"); // the reactions are not rated yet
  await page.getByLabel("Réactions vivantes 8c8c8c").selectOption("5");
  await expect(page.getByTestId("progress")).toHaveText("1 / 2 notés");

  await page.getByRole("button", { name: "Révéler" }).click();
  const revealed = page.getByTestId("revealed");
  await expect(revealed).toHaveCount(2);
  await expect(revealed.filter({ hasText: "Flash-Lite TTS, Sulafat" })).toContainText("0,0091 $ / min de parole · premier son 2,40 s");
  await expect(revealed.filter({ hasText: "Flash-Lite TTS, Sulafat" })).toContainText("réaction : premier son 1,30 s (max 1,90 s)");
  await expect(page.getByTestId("ranking").locator("thead")).toContainText("Réactions vivantes");
});
