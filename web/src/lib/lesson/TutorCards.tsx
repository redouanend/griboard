"use client";
// S11d: the choice of the tutor: four cards (initial on a coloured disc, name, character in one
// line, ▶ preview said in the tutor's voice). Gribou stays the mascot: the tutors have no face.
import { useEffect, useRef, useState } from "react";

import { chosenTutor, phraseUrl, playPhrase, readTutors, type TutorList } from "./tutors";

let listCache: Promise<TutorList | null> | null = null;

/** GET /api/voix/tuteurs once per page. */
export function fetchTutors(): Promise<TutorList | null> {
  listCache ??= fetch("/api/voix/tuteurs")
    .then((r) => (r.ok ? r.json() : null))
    .then(readTutors)
    .catch(() => null);
  return listCache;
}

export function useTutors(): TutorList | null {
  const [list, setList] = useState<TutorList | null>(null);
  useEffect(() => {
    let live = true;
    void fetchTutors().then((l) => live && setList(l));
    return () => {
      live = false;
    };
  }, []);
  return list;
}

export function TutorCards({ value, onChange, compact = false }: { value: string; onChange: (id: string) => void; compact?: boolean }) {
  const list = useTutors();
  const audio = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState("");
  useEffect(() => () => audio.current?.pause(), []);
  if (!list) return null;
  const chosen = chosenTutor(list, value);
  const preview = async (id: string) => {
    audio.current ??= new Audio();
    audio.current.pause();
    setPlaying(id);
    try {
      const res = await fetch(phraseUrl(id, "apercu"));
      const body = (await res.json()) as { url?: unknown };
      if (typeof body.url === "string") await playPhrase(audio.current, body.url);
    } finally {
      setPlaying((p) => (p === id ? "" : p));
    }
  };
  return (
    <fieldset className={`tutor-cards${compact ? " compact" : ""}`} data-testid="tutor-cards">
      <legend>Ton tuteur</legend>
      {list.tutors.map((t) => (
        <div key={t.id} className={`tutor-card${t.id === chosen.id ? " on" : ""}`} data-tutor={t.id}>
          <label>
            <input type="radio" name="tuteur" value={t.id} checked={t.id === chosen.id} onChange={() => onChange(t.id)} />
            <span className="tutor-initial" style={{ background: t.color }} aria-hidden="true">{t.name.slice(0, 1)}</span>
            <span className="tutor-name">{t.name}</span>
            {!compact && <span className="tutor-summary">{t.summary}</span>}
          </label>
          <button type="button" className="tutor-preview" data-action="tutor-preview" aria-label={`Écouter ${t.name}`}
            aria-pressed={playing === t.id} onClick={() => void preview(t.id)}>▶</button>
        </div>
      ))}
    </fieldset>
  );
}
