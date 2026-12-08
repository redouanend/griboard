// S14: the watermark of the home page: example lessons already written, played by the real
// player (no voice, no model call), one after the other.
import { EXAMPLES } from "@/lib/lesson/examples";

export interface Scene {
  example: string; // a name of lib/lesson/examples.ts
  subject: string;
  step: number; // index of the step the scene starts at
}

/** Four subjects (the « pages » examples: one board of 1600 × 900 at a time). */
export const SCENES: readonly Scene[] = [
  { example: "cone", subject: "maths", step: 1 },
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

export function sceneUrl(scene: Scene): string | null {
  return EXAMPLES.includes(scene.example) ? `/api/scenario/exemples/${scene.example}` : null;
}
