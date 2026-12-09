"use client";
// S14: the title of the home page written with the felt pen when the page arrives, like a line
// of the board: Caveat, rows revealed left to right behind the turquoise pen tip (the reveal
// and the tip of lib/board/Board.tsx), then the underline of the felt-pen marks
// (lib/board/marks.ts). Written at once for « prefers-reduced-motion ».
import { useEffect, useId, useRef, useState } from "react";

import { BRAND, clearWidths, DEFAULT_FONT, INK, textWidth } from "@/lib/board/fonts";
import { seedOf, underlinePath } from "@/lib/board/marks";
import { useReducedMotion } from "@/lib/home/motion";
import { revealRows, TITLE, titleFrame, titlePx, titleRows, type TitleFrame } from "@/lib/home/title";

const START: TitleFrame = { write: 0, underline: 0, done: false };
const WRITTEN: TitleFrame = { write: 1, underline: 1, done: true };
const UNDERLINE_SHARE = 0.56; // of the last row, centred (the mock-up); C2: under the letters, not through them

export function HandTitle({ text = TITLE }: { text?: string }) {
  const box = useRef<HTMLHeadingElement>(null);
  const clipId = useId();
  const reduced = useReducedMotion();
  const [width, setWidth] = useState(0);
  const [ready, setReady] = useState(false); // Caveat is loaded: the rows can be measured
  const [frame, setFrame] = useState<TitleFrame>(START);

  useEffect(() => {
    const el = box.current;
    if (!el) return;
    const observer = new ResizeObserver((entries) => setWidth(Math.floor(entries[0].contentRect.width)));
    observer.observe(el);
    return () => observer.disconnect();
  }, []);

  useEffect(() => {
    let live = true;
    const done = () => {
      if (!live) return;
      clearWidths(); // widths measured before the font came are wrong
      setReady(true);
    };
    document.fonts.load(`700 60px "${DEFAULT_FONT.family}"`, text).then(done, done);
    return () => {
      live = false;
    };
  }, [text]);

  useEffect(() => {
    if (!ready || reduced) return;
    let raf = 0;
    const t0 = performance.now();
    const tick = (now: number) => {
      const next = titleFrame(now - t0, text.length);
      setFrame(next);
      if (!next.done) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [ready, reduced, text]);

  const f = reduced ? WRITTEN : frame;
  const px = titlePx(width);
  const laid = ready && width > 0 ? titleRows(text, width, px, (s) => textWidth(s, px, DEFAULT_FONT, true)) : null;
  const reveal = laid ? revealRows(laid.rows, f.write) : null;
  const last = laid?.rows.at(-1);
  const under = last
    ? underlinePath([last.x + (last.w * (1 - UNDERLINE_SHARE)) / 2, last.top, last.w * UNDERLINE_SHARE, last.h], seedOf("accueil"), true)
    : "";
  return (
    <h1 ref={box} className="home-title" aria-label={text} data-testid="home-title" data-written={ready && f.done ? "1" : "0"}
      data-share={f.write.toFixed(2)}>
      {laid && reveal ? (
        <svg width={width} height={laid.height} viewBox={`0 0 ${width} ${laid.height}`} aria-hidden="true" overflow="visible">
          {f.write < 1 && (
            <clipPath id={clipId}>
              {laid.rows.map((r, i) => reveal.shown[i] > 0 && (
                <rect key={i} x={r.x - 8} y={r.top - 8} width={reveal.shown[i] + 8} height={r.h + 16} />
              ))}
            </clipPath>
          )}
          <g clipPath={f.write < 1 ? `url(#${clipId})` : undefined}>
            {laid.rows.map((r, i) => (
              <text key={i} x={r.x} y={r.base} fontFamily={`"${DEFAULT_FONT.family}"`} fontWeight={700} fontSize={px} fill={INK.light}>
                {r.text}
              </text>
            ))}
          </g>
          {f.underline > 0 && (
            <path data-testid="home-title-underline" d={under} fill="none" stroke={BRAND} strokeWidth={Math.max(3, px / 12)}
              strokeLinecap="round" pathLength={1} strokeDasharray={1} strokeDashoffset={1 - f.underline} />
          )}
          {reveal.tip && (
            <g transform={`translate(${reveal.tip[0]} ${reveal.tip[1]}) scale(${px / 60})`} pointerEvents="none">
              <g transform="rotate(-35)">
                <rect x={-5} y={-46} width={10} height={36} rx={3} fill={BRAND} opacity={0.9} />
                <path d="M-5 -10 L0 0 L5 -10 Z" fill={BRAND} />
              </g>
              <circle r={3.5} fill={BRAND} />
            </g>
          )}
        </svg>
      ) : (
        <span className="home-title-wait">{text}</span>
      )}
    </h1>
  );
}
