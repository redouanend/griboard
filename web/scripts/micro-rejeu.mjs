// S13y: replays a tuning recording (?dev=1, « Enregistrer 60 s ») in the voice detector and the
// echo filter of the code as it is now, and prints the decisions.
//   npm run micro:rejeu -- ..\docs\recette\micro-locales\micro-AAAAMMJJ-HHMMSS.json [--audio]
// SN4: `--fin=500,1300,2000` replays the end of speech with other delays (ms: sentence clearly
// over, neutral, sentence that goes on); without it, the delays of the code.
// `--audio` also writes the sound next to the file (to listen to it). Nothing is sent anywhere.
import { readFileSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { createServer } from "vite";

const file = process.argv.slice(2).find((a) => !a.startsWith("--"));
if (!file) {
  console.error("Usage : npm run micro:rejeu -- <fichier.json> [--audio] [--fin=500,1300,2000]");
  process.exit(1);
}
const rec = JSON.parse(readFileSync(file, "utf8"));
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const vite = await createServer({ root, configFile: false, server: { middlewareMode: true, hmr: false, ws: false }, appType: "custom", logLevel: "error", optimizeDeps: { noDiscovery: true } });
try {
  const { replayText } = await vite.ssrLoadModule("/src/lib/lesson/micReplay.ts");
  const { parseEndTuning } = await vite.ssrLoadModule("/src/lib/lesson/endpoint.ts");
  const fin = process.argv.find((a) => a.startsWith("--fin="));
  console.log(replayText(rec, parseEndTuning(fin ? fin.slice(6) : "")));
  if (process.argv.includes("--audio") && rec.audio) {
    const out = file.replace(/\.json$/i, "") + (rec.mime.includes("ogg") ? ".ogg" : ".webm");
    writeFileSync(out, Buffer.from(rec.audio, "base64"));
    console.log(`\nSon écrit dans ${out}`);
  }
} finally {
  await vite.close();
}
