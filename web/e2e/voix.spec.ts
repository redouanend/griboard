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
];
const entry = (voix: string, libelle: string) => ({ voix, libelle, fournisseur: "x", modele: "m", timbre: "grave", duree_s: 1, cout_usd: 0, mots_horodates: 0 });
const key = {
  simule: true,
  echantillons: {
    "0a0a0a": entry("a", "Voix A"), "1b1b1b": entry("b", "Voix B"), "2c2c2c": entry("a", "Voix A"),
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
