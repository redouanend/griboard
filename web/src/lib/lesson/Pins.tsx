"use client";

// S14f: the pins of the right margin (lib/lesson/pins.ts): the statement (foldable), the
// post-it « Ta question » (struck once answered), a new word and its definition. A click on a
// question or a word brings back to its moment of the lesson.

import { useState } from "react";

import type { Pin } from "./pins";

export function Pins({ pins, onGo }: { pins: readonly Pin[]; onGo: (seg: number) => void }) {
  const [folded, setFolded] = useState(false);
  if (!pins.length) return null;
  return (
    <aside className="pins" aria-label="Épingles de Gribou" data-testid="pins">
      {pins.map((pin) => {
        if (pin.kind === "statement") {
          return (
            <div key="statement" className="pin pin-statement" data-pin="statement" data-folded={folded ? "1" : "0"}>
              <span className="pin-head" aria-hidden="true" />
              <button type="button" className="pin-fold" data-action="pin-fold" aria-expanded={!folded} onClick={() => setFolded((f) => !f)}
                title={folded ? "Déplier ton énoncé" : "Replier ton énoncé"}>
                <b>Ton énoncé</b> <span aria-hidden="true">{folded ? "▸" : "▾"}</span>
              </button>
              {!folded && (pin.thumbnail
                // eslint-disable-next-line @next/next/no-img-element -- a private thumbnail served by the API
                ? <img src={pin.thumbnail} alt={`Ton énoncé : ${pin.title}`} />
                : <p>{pin.text || pin.title}</p>)}
            </div>
          );
        }
        if (pin.kind === "question") {
          return (
            <button key="question" type="button" className="pin pin-question" data-pin="question" data-done={pin.done ? "1" : "0"}
              onClick={() => onGo(pin.seg)} title="Revenir à ce moment de la leçon">
              <span className="pin-head" aria-hidden="true" />
              Ta question : {pin.done ? <s>{pin.text}</s> : <span>{pin.text}</span>}
            </button>
          );
        }
        return (
          <button key={`word-${pin.term}`} type="button" className="pin pin-word" data-pin="word"
            onClick={() => onGo(pin.seg)} title="Revenir à ce moment de la leçon">
            <span className="pin-head" aria-hidden="true" />
            <b>{pin.term}</b> : {pin.definition}
          </button>
        );
      })}
    </aside>
  );
}
