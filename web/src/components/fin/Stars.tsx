"use client";
// A3: « Il t'a plu, ce tableau ? » on a yellow post-it: 1 to 5 stars and an optional comment, asked once
// per lesson (the browser remembers it, the API refuses a second one).
import { useEffect, useState } from "react";

import { fetchEndState, keepRated, ratedHere, ratingBody, sendRating, STAR_LABELS } from "@/lib/fin/fin";

export function Stars({ lesson }: { lesson: string }) {
  const [state, setState] = useState<"ask" | "sent" | "hidden">(() =>
    typeof window !== "undefined" && ratedHere(window.localStorage, lesson) ? "hidden" : "ask");
  const [stars, setStars] = useState(0);
  const [hover, setHover] = useState(0);
  const [comment, setComment] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    if (state !== "ask") return;
    let gone = false;
    void fetchEndState(lesson).then((s) => {
      if (!gone && s?.note) setState("hidden"); // rated before (another device)
    });
    return () => {
      gone = true;
    };
  }, [lesson]); // eslint-disable-line react-hooks/exhaustive-deps -- once per lesson
  if (state === "hidden") return null;
  if (state === "sent") return <p className="end-stars-thanks" data-testid="end-stars-thanks" role="status">Merci, c&apos;est noté !</p>;
  const send = async () => {
    const body = ratingBody(stars, comment);
    if (!body) return;
    setSending(true);
    setError("");
    const out = await sendRating(lesson, body);
    setSending(false);
    if (out === "erreur") {
      setError("Ta note n'est pas partie : réessaie.");
      return;
    }
    keepRated(window.localStorage, lesson, body.etoiles);
    setState("sent");
  };
  const shown = hover || stars;
  return (
    <div className="end-stars" data-testid="end-stars" role="group" aria-label="Note du tableau">
      <p className="end-stars-ask">Il t&apos;a plu, ce tableau ?</p>
      <div className="end-stars-row" onMouseLeave={() => setHover(0)}>
        {[1, 2, 3, 4, 5].map((n) => (
          <button key={n} type="button" className={`end-star${n <= shown ? " on" : ""}`} data-star={n}
            aria-label={`${n} étoile${n > 1 ? "s" : ""} : ${STAR_LABELS[n - 1]}`} aria-pressed={n === stars}
            onMouseEnter={() => setHover(n)} onClick={() => setStars(n)}>★</button>
        ))}
        {shown > 0 && <span className="end-stars-label">{STAR_LABELS[shown - 1]}</span>}
      </div>
      {stars > 0 && (
        <div className="end-stars-more">
          <textarea className="end-stars-comment" data-testid="end-stars-comment" maxLength={500} rows={2}
            placeholder="Un mot pour nous ? (facultatif)" value={comment} onChange={(e) => setComment(e.target.value)} />
          <button type="button" className="end-choice primary end-stars-send" data-action="rate" disabled={sending} onClick={() => void send()}>
            Envoyer ma note
          </button>
          {error && <p className="end-stars-error" role="alert">{error}</p>}
        </div>
      )}
    </div>
  );
}
