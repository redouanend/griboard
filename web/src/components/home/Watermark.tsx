"use client";
// S14: the watermark at the top of the home page: example lessons (lib/home/scenes.ts) played
// by the real player, very light, taking turns about every 7 s with a fade. No voice, no model
// call: the examples come from the API as they are written (GET /scenario/exemples) and are
// laid out by it (POST /scenario/preparer). Nothing for « prefers-reduced-motion », nothing
// when the API does not answer. The player is loaded after the title is written.
import dynamic from "next/dynamic";
import { useEffect, useState } from "react";

import { DEFAULT_FONT, loadFonts } from "@/lib/board/fonts";
import { useReducedMotion } from "@/lib/home/motion";
import { metric, nextScene, SCENE_FADE_MS, SCENE_MS, SCENES, sceneUrl, WATERMARK_OPACITY, type Scene } from "@/lib/home/scenes";
import { preparerUrl } from "@/lib/lesson/settings";

import type { ReadyScene } from "./WatermarkScene";

// MathJax runs in the browser only, and only once the page is shown
const WatermarkScene = dynamic(() => import("./WatermarkScene").then((m) => m.WatermarkScene), { ssr: false });

export const WATERMARK_WAIT_MS = 3200; // the title is written first

async function loadScene(scene: Scene): Promise<ReadyScene | null> {
  try {
    const url = sceneUrl(scene);
    if (!url) return null;
    const src = await fetch(url);
    if (!src.ok) return null;
    const res = await fetch(preparerUrl(DEFAULT_FONT.key), {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: scene.metric ? metric(await src.text()) : await src.text(),
    });
    const body = await res.json();
    if (!res.ok || !body.scenario || !body.layout) return null;
    await loadFonts();
    return body as ReadyScene;
  } catch {
    return null;
  }
}

export function Watermark() {
  const reduced = useReducedMotion();
  const [scene, setScene] = useState<{ index: number; prepared: ReadyScene } | null>(null);
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (reduced) return;
    let live = true;
    let timer = 0;
    const cache = new Map<number, Promise<ReadyScene | null>>();
    const load = (i: number) => {
      const hit = cache.get(i);
      if (hit) return hit;
      const made = loadScene(SCENES[i]);
      cache.set(i, made);
      return made;
    };
    const show = async (i: number, failed: number) => {
      const prepared = await load(i);
      if (!live) return;
      if (!prepared) {
        // an example that cannot be loaded is passed; none can (API closed): no watermark
        if (failed + 1 < SCENES.length) void show(nextScene(i), failed + 1);
        return;
      }
      setScene({ index: i, prepared });
      timer = window.setTimeout(() => {
        setVisible(true);
        void load(nextScene(i)); // ready before its turn
        timer = window.setTimeout(() => {
          setVisible(false);
          timer = window.setTimeout(() => void show(nextScene(i), 0), SCENE_FADE_MS);
        }, SCENE_MS);
      }, 50);
    };
    timer = window.setTimeout(() => void show(0, 0), WATERMARK_WAIT_MS);
    return () => {
      live = false;
      window.clearTimeout(timer);
    };
  }, [reduced]);

  if (reduced || !scene) return null;
  return (
    <div className="home-watermark" aria-hidden="true" inert data-testid="home-watermark" data-scene={SCENES[scene.index].example}
      style={{ opacity: visible ? WATERMARK_OPACITY : 0, transitionDuration: `${SCENE_FADE_MS}ms` }}>
      <div className="home-watermark-board">
        <WatermarkScene key={scene.index} prepared={scene.prepared} step={SCENES[scene.index].step} />
      </div>
    </div>
  );
}
