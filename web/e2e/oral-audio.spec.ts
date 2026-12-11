// Q1 (« entendre »): real recordings played through Chrome's fake microphone
// (`--use-fake-device-for-media-stream --use-file-for-fake-audio-capture=<wav>%noloop`), one
// Chrome per file, headed (on Linux: under `xvfb-run`). Not in the short set: by hand only.
//
// 1. Does the browser's own recognition work in this mode? Checked first and written down (here,
//    Chrome answers `audio-capture`: its recognition never reads the fake device).
// 2. So the page goes through the recording (MediaRecorder) and a SIMULATED Voxtral: the voice
//    watch detects the voice on the real levels, the end of speech is found on the real silence,
//    the recording is sent; the simulated Voxtral gives back the transcript of that file
//    (`transcriptions.json` next to the recordings, written by
//    `uv run python -m app.generation.audio_oral --reel`), or the sentence itself when there is
//    none (then the word error rate is 0 by construction: only the chain is measured).
// 3. The word error rate of each transcript, and whether the direct order survives (the same
//    order read from the transcript as from the sentence).
//
// Recordings: docs/recette/audio/<dossier>/NN.wav (never committed; LISEZMOI.md). Without them
// the test is skipped. AUDIO_DIR changes the folder, AUDIO_MAX the number of files.
import fs from "node:fs";
import path from "node:path";

import { chromium, expect, test, type Browser } from "@playwright/test";

import { matchOrder } from "../src/lib/lesson/orders";

const ROOT = path.resolve(__dirname, "..", "..");
const DIR = path.resolve(ROOT, process.env.AUDIO_DIR ?? "docs/recette/audio/redouane-pc");
const MAX = Number(process.env.AUDIO_MAX ?? 40);
const CORPUS = path.resolve(ROOT, "api", "app", "generation", "corpus_oral.json");
const OUT = path.resolve(__dirname, ".results", "oral-audio");

type Entry = { id: string; famille: string; texte: string; audio?: string; attendu: { action: string } };

const files = fs.existsSync(DIR) ? fs.readdirSync(DIR).filter((f) => /^\d\d(-[\w-]+)?\.wav$/.test(f)).sort().slice(0, MAX) : [];
const corpus: Entry[] = JSON.parse(fs.readFileSync(CORPUS, "utf-8"));
const bySound = new Map(corpus.filter((e) => e.audio).map((e) => [e.audio as string, e]));
const known: Record<string, string> = (() => {
  const p = path.join(DIR, "transcriptions.json");
  return fs.existsSync(p) ? JSON.parse(fs.readFileSync(p, "utf-8")) : {};
})();

const words = (t: string) =>
  t
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[^a-z0-9]+/g, " ")
    .trim()
    .split(" ")
    .filter(Boolean);

/** Word error rate of `heard` against `reference` (substitutions, insertions, deletions). */
export function wer(reference: string, heard: string): number {
  const r = words(reference);
  const h = words(heard);
  if (!r.length) return h.length ? 1 : 0;
  let row = Array.from({ length: h.length + 1 }, (_, j) => j);
  for (let i = 1; i <= r.length; i++) {
    const next = [i];
    for (let j = 1; j <= h.length; j++) next[j] = Math.min(row[j] + 1, next[j - 1] + 1, row[j - 1] + (r[i - 1] === h[j - 1] ? 0 : 1));
    row = next;
  }
  return row[h.length] / r.length;
}

const orderOf = (t: string) => {
  const o = matchOrder(t);
  return o ? `${o.ordre}${o.etape !== undefined ? ` ${o.etape}` : ""}${o.valeur ? ` ${o.valeur}` : ""}` : "aucun";
};

/** The length of a PCM .wav (s), read from its header. */
function wavSeconds(file: string): number {
  const b = fs.readFileSync(file);
  const rate = b.readUInt32LE(28); // bytes per second
  let at = 12;
  while (at + 8 <= b.length) {
    const size = b.readUInt32LE(at + 4);
    if (b.toString("ascii", at, at + 4) === "data") return size / rate;
    at += 8 + size + (size % 2);
  }
  return 0;
}

async function launch(wav: string): Promise<Browser> {
  return chromium.launch({
    channel: process.env.PW_CHANNEL ?? "chrome",
    headless: false,
    args: ["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", `--use-file-for-fake-audio-capture=${wav}%noloop`, "--autoplay-policy=no-user-gesture-required"],
  });
}

test.describe.configure({ mode: "serial" });
test.skip(!files.length, `no recording in ${DIR} (docs/recette/audio/LISEZMOI.md)`);

test("the browser's own recognition with the fake microphone (checked, written down)", async ({ baseURL }) => {
  test.setTimeout(60_000);
  const browser = await launch(path.join(DIR, files[0]));
  try {
    const page = await browser.newPage();
    await page.goto(`${baseURL}/dev/micro`);
    const seen = await page.evaluate(
      () =>
        new Promise<string[]>((resolve) => {
          const log: string[] = [];
          const w = window as unknown as { SpeechRecognition?: new () => SpeechLike; webkitSpeechRecognition?: new () => SpeechLike };
          type SpeechLike = { lang: string; interimResults: boolean; continuous: boolean; start(): void; stop(): void; onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null; onerror: ((e: { error: string }) => void) | null; onend: (() => void) | null };
          const Ctor = w.SpeechRecognition ?? w.webkitSpeechRecognition;
          if (!Ctor) return resolve(["no recognition"]);
          const r = new Ctor();
          r.lang = "fr-FR";
          r.interimResults = true;
          r.continuous = true;
          r.onresult = (e) => log.push(`result: ${Array.from(e.results).map((x) => x[0].transcript).join(" ")}`);
          r.onerror = (e) => log.push(`error: ${e.error}`);
          r.onend = () => resolve([...log, "end"]);
          r.start();
          setTimeout(() => r.stop(), 8_000);
        }),
    );
    const works = seen.some((l) => l.startsWith("result:"));
    test.info().annotations.push({ type: "reconnaissance du navigateur", description: works ? "marche avec le faux micro" : `ne marche pas avec le faux micro (${seen.join(", ")}) : Voxtral simulé` });
    fs.mkdirSync(OUT, { recursive: true });
    fs.writeFileSync(path.join(OUT, "navigateur.txt"), `${works ? "marche" : "ne marche pas"} : ${seen.join(" | ")}\n`);
  } finally {
    await browser.close();
  }
});

test("each recording through the microphone, the recording and a simulated Voxtral", async ({ baseURL }) => {
  test.setTimeout(files.length * 45_000 + 30_000);
  const rows: { file: string; texte: string; heard: string; wer: number; bytes: number; recorded: number; length: number; endMs: number; want: string; got: string; survives: boolean }[] = [];
  for (const file of files) {
    const n = file.slice(0, 2);
    const entry = bySound.get(n);
    if (!entry) continue;
    const browser = await launch(path.join(DIR, file));
    try {
      const page = await browser.newPage();
      let bytes = 0;
      let sentAt = 0;
      let recorded = -1;
      await page.exposeFunction("__voxtral", (size: number, seconds: number) => {
        bytes = size;
        recorded = seconds;
        sentAt = Date.now();
        return known[file] ?? known[n] ?? entry.texte;
      });
      await page.addInitScript(() => {
        const w = window as unknown as Record<string, unknown>;
        delete w.SpeechRecognition; // the browser's recognition cannot read the fake device
        delete w.webkitSpeechRecognition;
        // the length of what was recorded (the end of speech found on the real silence)
        w.__transcribe = async (audio: Blob) => {
          let seconds = -1;
          try {
            seconds = (await new AudioContext().decodeAudioData(await audio.arrayBuffer())).duration;
          } catch {
            // not decodable: the length stays unknown
          }
          return (w.__voxtral as (n: number, s: number) => Promise<string>)(audio.size, seconds);
        };
      });
      const t0 = Date.now();
      await page.goto(`${baseURL}/dev/micro`);
      await expect(page.getByTestId("kind")).toHaveText("recorder");
      await page.getByTestId("start").click();
      const heard = page.getByTestId("heard");
      await expect(heard).not.toHaveText(/^(—|…)$/, { timeout: 30_000 });
      const text = (await heard.innerText()).trim();
      const want = orderOf(entry.texte);
      const got = orderOf(text);
      rows.push({ file, texte: entry.texte, heard: text, wer: wer(entry.texte, text), bytes, recorded, length: wavSeconds(path.join(DIR, file)), endMs: sentAt ? sentAt - t0 : -1, want, got, survives: want === got });
    } finally {
      await browser.close();
    }
  }
  const mean = rows.reduce((a, r) => a + r.wer, 0) / Math.max(1, rows.length);
  const survived = rows.filter((r) => r.want !== "aucun" && r.survives).length;
  const orders = rows.filter((r) => r.want !== "aucun").length;
  const wrong = rows.filter((r) => r.want === "aucun" && r.got !== "aucun").length;
  const source = Object.keys(known).length ? "transcriptions.json (Voxtral réel)" : "la phrase elle-même (Voxtral simulé parfait)";
  const report = [
    `# Oral audio — ${path.relative(ROOT, DIR)} — ${new Date().toLocaleDateString("fr-FR")}`,
    "",
    `- Fichiers : ${rows.length} ; transcription : ${source}`,
    `- Taux d'erreur de mots moyen : ${(mean * 100).toFixed(1)} %`,
    `- Ordres directs qui survivent : ${survived}/${orders} ; ordre direct à tort : ${wrong}`,
    "",
    "| Fichier | Phrase | Transcription | TEM | Fichier (s) | Enregistré (s) | Ordre attendu | Ordre lu |",
    "|---|---|---|---|---|---|---|---|",
    ...rows.map((r) => `| ${r.file} | ${r.texte} | ${r.heard} | ${(r.wer * 100).toFixed(0)} % | ${r.length.toFixed(2)} | ${r.recorded >= 0 ? r.recorded.toFixed(2) : "?"} | ${r.want} | ${r.got}${r.survives ? "" : " ✗"} |`),
    "",
  ].join("\n");
  fs.mkdirSync(OUT, { recursive: true });
  fs.writeFileSync(path.join(OUT, "rapport.md"), report);
  console.log(report);
  // the chain itself: every recording detected, recorded, sent and transcribed
  expect(rows.length).toBe(files.filter((f) => bySound.has(f.slice(0, 2))).length);
  for (const r of rows) expect(r.bytes, r.file).toBeGreaterThan(1000);
  if (!Object.keys(known).length) {
    expect(survived).toBe(orders); // a perfect transcript: every direct order survives
    expect(wrong).toBe(0);
  }
});
