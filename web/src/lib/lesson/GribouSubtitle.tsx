"use client";
// S12b: what Gribou says, in the subtitle band, with a small turquoise « Gribou » mark; the
// words already said are dark (its audio clock), the next ones light.
import { useEffect, useState } from "react";

import { saidWords, type GribouLine } from "./gribou";
import { Notation } from "./notation";

export function GribouSubtitle({ line, px }: { line: GribouLine; px: number }) {
  const [t, setT] = useState(0);
  useEffect(() => {
    let raf = 0;
    const tick = () => {
      setT(line.clock());
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [line]);
  const words = line.words?.length ? line.words.map((w) => w.word) : line.text.split(/\s+/).filter(Boolean);
  const said = saidWords(line.words, t, line.text);
  return (
    <div className="subtitle gribou-subtitle" aria-live="polite" data-testid="gribou-subtitle" style={{ fontSize: `${px}px` }}>
      <span className="pill" data-cover="">
        <span className="who">Gribou</span>{" "}
        {words.map((w, i) => (
          <span key={i} className={i < said ? "w said" : "w"}><Notation text={w} />{i < words.length - 1 ? " " : ""}</span>
        ))}
      </span>
    </div>
  );
}
