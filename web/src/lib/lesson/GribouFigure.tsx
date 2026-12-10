// S12b: Gribou drawn in code (the same drawing as docs/design/gribou.svg) so that its face can
// change: at rest, asking (a « ? » bubble; the hop is CSS), happy (big smile, eyes closed in
// arcs), puzzled (a raised brow, a wavy mouth, a hand scratching its head).
// SG1: poses (the movement is CSS on the classes below, cut with reduced motion): walk (legs),
// point and pen (the felt arm), think (a hand at its chin, three dots), draw (a doodle in the
// air), tap (a foot), clap (two hands); `look`: its pupils turn to one side (a peek).
// G2: scratch (a short wait: it scratches its head, eyes up, thinking).
import type { Mood } from "./gribou";
import type { Pose } from "./gribou-anim";
import "./gribou-g2.css";

const INK = "#0E8C96";

export function GribouFigure({ mood, pose = "", look = 0 }: { mood: Mood; pose?: Pose; look?: -1 | 0 | 1 }) {
  const happy = mood === "happy";
  const puzzled = mood === "puzzled";
  const clap = pose === "clap";
  const scratch = pose === "scratch";
  const arm = { fill: "none", stroke: INK, strokeWidth: 3.5, strokeLinecap: "round" as const };
  return (
    <svg viewBox="0 0 140 150" width={56} height={56} aria-hidden="true" data-mood={mood || "repos"} data-pose={pose || undefined} overflow="visible">
      <path className="leg leg-l" d="M50 124 L46 136" stroke={INK} strokeWidth={4} strokeLinecap="round" />
      <path className="leg leg-r" d="M90 124 L94 136" stroke={INK} strokeWidth={4} strokeLinecap="round" />
      <path d="M70 28 C 98 24, 118 46, 116 76 C 115 106, 96 124, 68 124 C 40 124, 22 104, 24 76 C 26 48, 44 30, 70 28 Z" fill="#CBEFF1" stroke={INK} strokeWidth={4} strokeLinejoin="round" />
      <path d="M58 24 C 60 14, 66 12, 68 22 M74 22 C 78 10, 86 12, 82 26" fill="none" stroke={INK} strokeWidth={3.5} strokeLinecap="round" />
      {happy ? (
        <path className="eyes" d="M46 72 Q56 60 66 72 M76 72 Q86 60 96 72" fill="none" stroke="#1F2A2B" strokeWidth={4} strokeLinecap="round" />
      ) : (
        <g className="eyes">
          <ellipse cx="56" cy="70" rx="11" ry="13" fill="#fff" stroke={INK} strokeWidth={2} />
          <ellipse cx="86" cy="70" rx="11" ry="13" fill="#fff" stroke={INK} strokeWidth={2} />
          <g className="pupils" transform={`translate(${look * 3.5 - (look ? 2 : 0)} ${pose === "think" || scratch ? -6 : look ? -3 : 0})`}>
            <circle cx="58" cy="73" r="5.5" fill="#1F2A2B" /><circle cx="88" cy="73" r="5.5" fill="#1F2A2B" />
            <circle cx="60" cy="71" r="2" fill="#fff" /><circle cx="90" cy="71" r="2" fill="#fff" />
          </g>
        </g>
      )}
      {puzzled && <path className="brow" d="M76 50 Q86 44 96 50" fill="none" stroke={INK} strokeWidth={3.5} strokeLinecap="round" />}
      <path className="mouth" fill="none" stroke={INK} strokeWidth={3.5} strokeLinecap="round"
        d={happy ? "M56 94 Q71 114 86 94" : puzzled ? "M60 100 Q65 95 71 100 Q77 105 82 100" : mood === "ask" ? "M64 98 Q71 106 78 98 Q71 94 64 98" : pose === "think" || scratch ? "M62 100 Q70 97 78 100" : "M60 96 Q71 106 82 96"} />
      {(puzzled || scratch) && <path className="arm-scratch" d="M27 90 Q4 56 38 36" {...arm} />}
      {scratch && <g className="dots" fill={INK}><circle cx="114" cy="24" r="4" /><circle cx="126" cy="13" r="5" /><circle cx="140" cy="0" r="6" /></g>}
      {pose === "think" && (
        <>
          <path className="arm-think" d="M28 92 Q30 116 56 110" {...arm} />
          <g className="dots" fill={INK}><circle cx="114" cy="24" r="4" /><circle cx="126" cy="13" r="5" /><circle cx="140" cy="0" r="6" /></g>
        </>
      )}
      {clap ? (
        <>
          <path className="arm-clap arm-clap-l" d="M28 88 Q40 112 66 102" {...arm} />
          <path className="arm-clap arm-clap-r" d="M112 88 Q100 112 74 102" {...arm} />
          <path className="sparks" d="M70 90 L70 82 M60 93 L55 87 M80 93 L85 87" {...arm} strokeWidth={2.5} />
        </>
      ) : (
        <g className="arm-pen">
          <path d="M112 92 Q124 88 126 76" {...arm} />
          <g transform="rotate(25 126 70)"><rect x="122" y="48" width="9" height="26" rx="2" fill="#0A6C74" /><path d="M122 74 L131 74 L126.5 82 Z" fill="#E7E3D8" /></g>
        </g>
      )}
      {pose === "draw" && <path className="doodle" d="M124 40 q7 -16 14 0 t14 0 q-8 16 -20 8" pathLength={1} fill="none" stroke={INK} strokeWidth={3} strokeLinecap="round" />}
    </svg>
  );
}
