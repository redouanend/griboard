"use client";
// Dev page (S05b): the whole built-in symbol library at a glance, with its anchors.
import { useEffect, useState } from "react";

import "@/lib/board/fonts.css";
import { StaticDrawing, type Theme } from "@/lib/board/Board";
import { DEFAULT_FONT, INK, loadFonts } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import type { Element } from "@/lib/board/state";
import { BOARD_BG } from "@/lib/board/text";

interface Variant {
  label: string;
  group: Element & { anchors: Record<string, [number, number]> };
  dark: Prepared["dark"];
}
interface Sym {
  name: string;
  domain: string;
  doc?: string;
  priority?: string;
  alias?: { fr: string[]; en: string[] };
  params?: Record<string, { default: number | string }>;
  exemple?: string; // example label, handwritten at the `label` (or `centre`) anchor
  variants: Variant[];
}

const CELL = 220;

function bounds(v: Variant): [number, number, number, number] {
  // a generous box around the anchors and a 70 px margin: symbols are small
  const pts = Object.values(v.group.anchors);
  const xs = [0, ...pts.map((p) => p[0])];
  const ys = [0, ...pts.map((p) => p[1])];
  return [Math.min(...xs) - 70, Math.min(...ys) - 70, Math.max(...xs) + 70, Math.max(...ys) + 70];
}

export default function Symboles() {
  const [symbols, setSymbols] = useState<Sym[] | null>(null);
  const [theme, setTheme] = useState<Theme>("light");
  const [rough, setRough] = useState(1);
  const [error, setError] = useState("");
  useEffect(() => {
    loadFonts().catch(() => undefined);
    fetch("/api/scenario/symboles")
      .then((r) => r.json())
      .then((d) => setSymbols(d.symbols))
      .catch((e) => setError(String(e)));
  }, []);
  return (
    <main style={{ padding: 16, fontFamily: "system-ui", background: theme === "dark" ? "#14181d" : "#fff", color: theme === "dark" ? "#ddd" : "#222" }}>
      <h1>Bibliothèque de symboles (dev)</h1>
      <p>
        <label>
          Thème{" "}
          <select value={theme} onChange={(e) => setTheme(e.target.value as Theme)} aria-label="Thème">
            <option value="light">Clair</option>
            <option value="dark">Sombre</option>
          </select>
        </label>{" "}
        <label>
          Trait fait main <input type="range" min={0} max={1.5} step={0.25} value={rough} onChange={(e) => setRough(Number(e.target.value))} aria-label="Trait fait main" />
        </label>{" "}
        {symbols && <span data-count={symbols.length}>{symbols.length} symboles · points d’accroche en rouge</span>}
        {error && <span>{error}</span>}
      </p>
      <div style={{ display: "flex", flexWrap: "wrap", gap: 12 }}>
        {symbols?.flatMap((s) =>
          s.variants.map((v, i) => {
            const [x0, y0, x1, y1] = bounds(v);
            const size = Math.max(x1 - x0, y1 - y0);
            return (
              <figure key={`${s.name}-${i}`} data-symbol={s.name} style={{ margin: 0, width: CELL, border: "1px solid #8884", borderRadius: 8, padding: 6 }}>
                <svg viewBox={`${x0} ${y0} ${size} ${size}`} width={CELL - 12} height={CELL - 12} style={{ background: BOARD_BG[theme], borderRadius: 4 }}>
                  <StaticDrawing els={[v.group]} theme={theme} rough={rough} dark={v.dark} font={DEFAULT_FONT} />
                  {Object.entries(v.group.anchors).map(([n, [x, y]]) => (
                    <g key={n}>
                      <circle cx={x} cy={y} r={size / 110} fill="#E0245E" />
                      {/* the example label stands at this anchor: its name would overlap it */}
                      {!(s.exemple && n === (v.group.anchors.label ? "label" : "centre")) && (
                      <text x={x + size / 80} y={y - size / 80} fontSize={size / 18} fill="#E0245E" fontFamily={`"${DEFAULT_FONT.family}"`}>{n}</text>
                      )}
                    </g>
                  ))}
                  {s.exemple && (v.group.anchors.label ?? v.group.anchors.centre) && (
                    <text
                      x={(v.group.anchors.label ?? v.group.anchors.centre)[0]}
                      y={(v.group.anchors.label ?? v.group.anchors.centre)[1] + size / 40}
                      textAnchor="middle"
                      fontSize={size / 9}
                      fill={INK[theme]}
                      fontFamily={`"${DEFAULT_FONT.family}"`}
                      data-exemple={s.exemple}
                    >
                      {s.exemple}
                    </text>
                  )}
                </svg>
                <figcaption style={{ fontSize: 12 }}>
                  <strong>lib:{s.name}</strong> {s.priority} · {s.domain}
                  {v.label && <div>{v.label}</div>}
                  {s.params && i === 0 && <div>paramètres : {Object.entries(s.params).map(([k, p]) => `${k}=${p.default}`).join(", ")}</div>}
                </figcaption>
              </figure>
            );
          }),
        )}
      </div>
    </main>
  );
}
