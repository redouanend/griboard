"use client";
// S11d: the choice of the tutor: four cards (initial on a coloured disc, name, character in one
// line, ▶ preview said in the tutor's voice). Gribou stays the mascot: the tutors have no face.
import { useEffect, useRef, useState } from "react";
import { portraitUrl } from "./tutor-choice";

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

/** S11f: one voice at a time: a preview first pauses the lesson (the student starts it again
 * when they want), then says the tutor's presentation. */
export async function previewTutor(
  id: string,
  io: { stop: () => void; pauseLesson?: () => void; fetchUrl: (id: string) => Promise<string | null>; play: (url: string) => Promise<unknown> },
): Promise<void> {
  io.stop();
  io.pauseLesson?.();
  const url = await io.fetchUrl(id);
  if (url) await io.play(url);
}

export function TutorCards({ value, onChange, compact = false, onPreview }: {
  value: string; onChange: (id: string) => void; compact?: boolean; onPreview?: () => void;
}) {
  const list = useTutors();
  const audio = useRef<HTMLAudioElement | null>(null);
  const [playing, setPlaying] = useState("");
  useEffect(() => () => audio.current?.pause(), []);
  if (!list) return null;
  const chosen = chosenTutor(list, value);
  const preview = async (id: string) => {
    const el = (audio.current ??= new Audio());
    setPlaying(id);
    try {
      await previewTutor(id, {
        stop: () => el.pause(),
        pauseLesson: onPreview,
        fetchUrl: async (tid) => {
          const body = (await (await fetch(phraseUrl(tid, "apercu"))).json()) as { url?: unknown };
          return typeof body.url === "string" ? body.url : null;
        },
        play: (url) => playPhrase(el, url),
      });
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
            {/* eslint-disable-next-line @next/next/no-img-element -- a small static SVG portrait */}
            <img className="tutor-initial" src={portraitUrl(t.id)} alt="" width={36} height={36} style={{ background: t.color }} />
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
