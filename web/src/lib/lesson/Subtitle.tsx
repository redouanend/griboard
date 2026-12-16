"use client";
// Karaoke subtitle in the band reserved at the bottom of the board (never over the drawing,
// hidden during a pause): a small pill, one line on
// a computer, two at most on a phone; the words already said are dark, the next ones light.
// Long sentences are cut into chunks that fit the pill; the chunk shown follows the voice.
import { memo, useMemo } from "react";

import { FONTS, textWidth } from "@/lib/board/fonts";
import type { Segment } from "@/lib/board/timing";

import { chunkAt, chunkWords, saidCount, speechEnd, wordTimingsOf } from "./words";
import { Notation } from "./notation";

const LEXEND = FONTS.find((f) => f.key === "Lexend") ?? FONTS[0];
const FONT_SHARE = 0.0165; // font size / board width (≈ 26 px on the 1600 px board)
const MIN_PX = 13;
const LINE_SHARE = 0.72; // widest line / board width
const AFTER_SPEECH = 0.8; // the pill stays this long after the last word (s at 1x)

export function subtitlePx(frameWidth: number): number {
  return Math.max(MIN_PX, frameWidth * FONT_SHARE);
}

interface Props {
  seg: Segment;
  t: number; // seconds from the start of the beat, at 1x
  frameWidth: number;
  px?: number; // MOB1: the font size on a phone held upright (else the frame's share)
  lines: 1 | 2;
}

function SubtitleView({ seg, t, frameWidth, lines, px: fixedPx }: Props) {
  const words = useMemo(() => wordTimingsOf(seg), [seg]);
  const px = fixedPx ?? subtitlePx(frameWidth);
  const starts = useMemo(() => {
    const max = frameWidth * LINE_SHARE * lines * (lines > 1 ? 0.92 : 1); // a wrapped line is not full
    return chunkWords(words.map((w) => w.word), max, (s) => textWidth(s, px, LEXEND));
  }, [words, frameWidth, lines, px]);
  if (!words.length || t > speechEnd(words) + AFTER_SPEECH) return null;
  const said = saidCount(words, t);
  const k = chunkAt(starts, said);
  const from = starts[k];
  const to = k + 1 < starts.length ? starts[k + 1] : words.length;
  return (
    <div className="subtitle" data-lines={lines} aria-live="off"
      style={{ fontSize: `${px}px` }} data-testid="subtitle" data-said={said} data-words={words.length}>
      <span className="pill" data-cover="">
        {words.slice(from, to).map((w, i) => (
          <span key={from + i} className={from + i < said ? "w said" : "w"}><Notation text={w.word} />{from + i < to - 1 ? " " : ""}</span>
        ))}
      </span>
    </div>
  );
}

export const Subtitle = memo(SubtitleView);
