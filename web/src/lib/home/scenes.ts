// S14: the watermark of the home page: example lessons already written, played by the real
// player (no voice, no model call), one after the other.
import { EXAMPLES } from "@/lib/lesson/examples";

export interface Scene {
  example: string; // a name of lib/lesson/examples.ts
  subject: string;
  step: number; // index of the step the scene starts at
  metric?: boolean; // C2: an example written in feet is shown in metres
}

/** Four subjects (the « pages » examples: one board of 1600 × 900 at a time). */
export const SCENES: readonly Scene[] = [
  { example: "cone", subject: "maths", step: 1, metric: true },
  { example: "histoire", subject: "histoire", step: 0 },
  { example: "pont", subject: "physique", step: 2 },
  { example: "gradient", subject: "informatique", step: 2 },
];

export const SCENE_MS = 7000; // a scene stays about 7 s
export const SCENE_FADE_MS = 1000;
export const WATERMARK_OPACITY = 0.18;

export function nextScene(i: number, n = SCENES.length): number {
  return n > 0 ? (i + 1) % n : 0;
}

/** B0d: the scene already laid out, a static file (web/public/filigrane, written by
 * scripts/filigrane.py with `metric` applied): no call to the API on the home page. */
export function sceneUrl(scene: Scene): string | null {
  return EXAMPLES.includes(scene.example) ? `/filigrane/${scene.example}.json` : null;
}

/** C2 (B0d: applied by scripts/filigrane.py, which repeats it in Python): the cone example is written in feet (« 2 ft³/min »): on the home page it is shown in
 * metres (same numbers; only the watermark, the example itself is unchanged). `json`: the text
 * of the example as the API gives it. */
export function metric(json: string): string {
  return json
    .replace(/\bft\b/g, "m")
    .replace(/\bpieds cubes\b/g, "mètres cubes")
    .replace(/\bpied(s?)\b/g, "mètre$1");
}
