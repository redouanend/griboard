// MOB2 (iPhone of 19/12, 19 h 20: « la caméra montre parfois mal où le tuteur écrit »): on a
// phone, at every beat of the demonstration lessons (prepared by the API: fixtures/mob2-*.json),
// what the beat writes is in the image, readable, upright and sideways; the « Au programme »
// is readable when the camera goes to it.
import { readFileSync } from "node:fs";
import { join } from "node:path";

import { describe, expect, it } from "vitest";

import { programmeCard, programmeView, TRANSITION_TAIL, withTransitions } from "@/lib/lesson/transitions";
import type { Scenario } from "@/lib/scenario/types";

import { blocksAt, ownBoxes, phoneView, stepTexts } from "./cadrage";
import { cameraAt, cameraShots, screenView, VIEW_H, VIEW_W, type Insets } from "./camera";
import type { Box, Layout } from "./prepared";
import { buildLesson, READING_CPS } from "./timing";

const load = (name: string): { scenario: Scenario; layout: Layout } =>
  JSON.parse(readFileSync(join(__dirname, "fixtures", `mob2-${name}.json`), "utf8"));

// the iPhone of Redouane (393 × 852), and what Safari leaves of it with its bars (393 × 660);
// sideways: 852 × 393 and 730 × 333. The insets: the bars of the lesson (LessonScreen).
const PHONES: { name: string; screen: [number, number]; insets: Insets; sideways: boolean }[] = [
  { name: "portrait 393×852", screen: [393, 852], insets: { top: 92, right: 0, bottom: 96 + 57, left: 0 }, sideways: false },
  { name: "portrait 393×660", screen: [393, 660], insets: { top: 92, right: 0, bottom: 96 + 57, left: 0 }, sideways: false },
  { name: "paysage 852×393", screen: [852, 393], insets: { top: 48, right: 0, bottom: 88, left: 0 }, sideways: true },
  { name: "paysage 730×333", screen: [730, 333], insets: { top: 48, right: 0, bottom: 88, left: 0 }, sideways: true },
];

const DESK: [number, number] = [1440, 900];
const DESK_INSETS: Insets = { top: 64, right: 0, bottom: 120, left: 0 };

/** The part of the notebook no control covers, for the full-screen view `v`. */
function seen(v: Box, screen: [number, number], insets: Insets): Box {
  const s = screen[0] / v[2];
  return [v[0] + insets.left / s, v[1] + insets.top / s, (screen[0] - insets.left - insets.right) / s, (screen[1] - insets.top - insets.bottom) / s];
}
/** The share of box `b` inside `v`. */
const shown = (b: Box, v: Box) =>
  (Math.max(0, Math.min(b[0] + b[2], v[0] + v[2]) - Math.max(b[0], v[0])) * Math.max(0, Math.min(b[1] + b[3], v[1] + v[3]) - Math.max(b[1], v[1]))) / (b[2] * b[3]);
const inside = (b: Box, v: Box, slack = 2) =>
  b[0] >= v[0] - slack && b[1] >= v[1] - slack && b[0] + b[2] <= v[0] + v[2] + slack && b[1] + b[3] <= v[1] + v[3] + slack;

describe.each(["reservoir", "cone-cahier", "probas-cahier"])("MOB2: %s on a phone", (name) => {
  const { scenario, layout } = load(name);
  const cahier = layout.cahier!;
  const lesson = withTransitions(buildLesson(scenario, READING_CPS), scenario, true);
  const planView = programmeView(scenario, layout, VIEW_W, VIEW_H);
  const card = programmeCard(scenario, layout)?.box ?? null;
  const shots = cameraShots(lesson, cahier, { view: planView, back: TRANSITION_TAIL });

  it.each(PHONES)("$name: what each beat writes is in the image, readable", ({ screen, insets, sideways }) => {
    const aspect = (screen[0] - insets.left - insets.right) / (screen[1] - insets.top - insets.bottom);
    const misses: string[] = [];
    const small: string[] = [];
    let beats = 0;
    lesson.forEach((seg, i) => {
      if (seg.kind !== "beat") return;
      const blocks = blocksAt(cahier.blocks, layout.els, lesson, i);
      // each act that draws, at the end of its writing (the pen there)
      seg.acts.forEach((a, k) => {
        if (!ownBoxes([{ stepId: seg.stepId, acts: [a] }], 0, blocks).length) return;
        beats++;
        const t = Math.min((a as { t1?: number }).t1 ?? a.t0, seg.dur * 0.6);
        const own = ownBoxes(lesson, i, blocks, t); // the pen, as the lesson screen sees it
        const view = cameraAt(lesson, shots, i, t);
        const target = phoneView(view, own, stepTexts(lesson, i, blocks), card, false, aspect, sideways);
        const full = screenView(target, screen, insets);
        const area = seen(full, screen, insets);
        // what a laptop shows of the API's view (1440 × 900, its bars)
        const before = seen(screenView(view, DESK, DESK_INSETS), DESK, DESK_INSETS);
        const s = screen[0] / full[2];
        const s0 = screen[0] / screenView(view, screen, insets)[2];
        for (const b of own) {
          // what the API's view itself leaves out (its camera elsewhere) is not the phone's
          if (Math.min(b[1] + b[3], before[1] + before[3]) - Math.max(b[1], before[1]) < b[3] / 2) continue;
          // in the image: as much of it as a laptop shows (whole when the laptop shows it whole);
          // a block wider than the phone: its start, as much of its height
          const wider = b[2] > area[2];
          const start: Box = wider ? [b[0], b[1], area[2], b[3]] : b;
          const fit = shown(start, area) >= Math.min(1, shown(b, before)) - 0.02;
          if (!fit) misses.push(`${seg.stepId}#${seg.index}.${k} [${b.map(Math.round).join(",")}] ${Math.round(shown(start, area) * 100)} % vu (ordinateur ${Math.round(shown(b, before) * 100)} %)`);
          // readable: never smaller than the API's view; upright, never the whole page width
          // (text ≈ 8 px) unless the pen draws a figure that wide
          if (s < s0 * 0.99 || (!sideways && b[2] <= 700 && s < 0.5)) small.push(`${seg.stepId}#${seg.index}.${k} ×${s.toFixed(2)} (API ×${s0.toFixed(2)})`);
        }
      });
    });
    expect(small).toEqual([]);
    expect(beats).toBeGreaterThan(5);
    expect(misses).toEqual([]);
  });

  it("upright, the « Au programme » is readable when the camera is on it (waiting, passage, end)", () => {
    if (!planView || !card) return;
    const [screen, insets] = [[393, 852] as [number, number], PHONES[0].insets];
    const aspect = (screen[0] - insets.left - insets.right) / (screen[1] - insets.top - insets.bottom);
    const target = phoneView(planView, [], [], card, true, aspect);
    const full = screenView(target, screen, insets);
    const area = seen(full, screen, insets);
    expect(inside(card, area, 4)).toBe(true); // the whole card, never cut by the edges
    expect(screen[0] / full[2]).toBeGreaterThan(0.75); // its lines ≈ 15 px (before: 0.25)
  });
});
