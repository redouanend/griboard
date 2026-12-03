// S12b: Gribou drawn in code (the same drawing as docs/design/gribou.svg) so that its face can
// change: at rest, asking (a « ? » bubble; the hop is CSS), happy (big smile, eyes closed in
// arcs), puzzled (a raised brow, a wavy mouth). S14 adds more expressions.
import type { Mood } from "./gribou";

const INK = "#0E8C96";

export function GribouFigure({ mood }: { mood: Mood }) {
  const happy = mood === "happy";
  const puzzled = mood === "puzzled";
  return (
    <svg viewBox="0 0 140 150" width={56} height={56} aria-hidden="true" data-mood={mood || "repos"}>
      <path d="M70 28 C 98 24, 118 46, 116 76 C 115 106, 96 124, 68 124 C 40 124, 22 104, 24 76 C 26 48, 44 30, 70 28 Z" fill="#CBEFF1" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
      <path d="M58 24 C 60 14, 66 12, 68 22 M74 22 C 78 10, 86 12, 82 26" fill="none" stroke={INK} strokeWidth={3.5} strokeLinecap="round" />
      {happy ? (
        <path className="eyes" d="M46 72 Q56 60 66 72 M76 72 Q86 60 96 72" fill="none" stroke="#1F2A2B" strokeWidth={4} strokeLinecap="round" />
      ) : (
        <g className="eyes">
          <ellipse cx="56" cy="70" rx="11" ry="13" fill="#fff" stroke={INK} strokeWidth={2} />
          <ellipse cx="86" cy="70" rx="11" ry="13" fill="#fff" stroke={INK} strokeWidth={2} />
          <circle cx="58" cy="73" r="5.5" fill="#1F2A2B" /><circle cx="88" cy="73" r="5.5" fill="#1F2A2B" />
          <circle cx="60" cy="71" r="2" fill="#fff" /><circle cx="90" cy="71" r="2" fill="#fff" />
        </g>
      )}
      {puzzled && <path className="brow" d="M76 50 Q86 44 96 50" fill="none" stroke={INK} strokeWidth={3.5} strokeLinecap="round" />}
      <path className="mouth" fill="none" stroke={INK} strokeWidth={3.5} strokeLinecap="round"
        d={happy ? "M56 94 Q71 114 86 94" : puzzled ? "M60 100 Q65 95 71 100 Q77 105 82 100" : mood === "ask" ? "M64 98 Q71 106 78 98 Q71 94 64 98" : "M60 96 Q71 106 82 96"} />
      <path d="M112 92 Q124 88 126 76" fill="none" stroke={INK} strokeWidth={3.5} strokeLinecap="round" />
      <g transform="rotate(25 126 70)"><rect x="122" y="48" width="9" height="26" rx="2" fill="#0A6C74" /><path d="M122 74 L131 74 L126.5 82 Z" fill="#E7E3D8" /></g>
      <path d="M50 124 L46 136 M90 124 L94 136" stroke={INK} strokeWidth={4} strokeLinecap="round" />
    </svg>
  );
}
