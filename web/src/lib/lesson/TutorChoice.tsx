"use client";
// S14d: the card « Avec qui tu veux travailler ? » over the board, while the lesson is written
// (it hides the wait). First lesson: the four tutors with their portrait. C2: no « Écouter »
// button: a click on a tutor chooses it and plays its voice at once; a click on another one
// cuts the first voice and plays the second. Later: the tutor kept, 5 s with « Changer », then
// the lesson starts.
import { useEffect, useLayoutEffect, useRef, useState } from "react";

import { floor } from "./floor";
import { fetchTutors, previewTutor } from "./TutorCards";
import { cardStart, goLabel, KNOWN_MS, portraitUrl, type CardMode } from "./tutor-choice";
import { phraseUrl, playPhrase, type TutorList } from "./tutors";

export function TutorChoice({ setting, onDone }: {
  /** The tutor kept in the browser ("": none yet). */
  setting: string;
  /** The tutor to work with ("": the list could not be read); `clicked`: by a click of the student. */
  onDone: (id: string, clicked: boolean) => Promise<void> | void;
}) {
  const [list, setList] = useState<TutorList | null>(null);
  const [mode, setMode] = useState<CardMode>("first");
  const [picked, setPicked] = useState("");
  const [playing, setPlaying] = useState("");
  const [leaving, setLeaving] = useState(false);
  const audio = useRef<HTMLAudioElement | null>(null);
  const done = useRef(false);
  const turn = useRef(0); // the last click on a tutor: only its voice plays
  // R15 (retour 85): while the card is open, nothing of the lesson speaks (the welcome, Gribou,
  // the programme): the floor of the voices is the card's until it leaves
  const held = useRef(false);
  const release = () => {
    if (!held.current) return;
    held.current = false;
    floor.cardOpen(false);
  };
  useLayoutEffect(() => {
    if (!done.current) {
      held.current = true;
      floor.cardOpen(true);
    }
    return release;
  }, []); // once: the card opens, then leaves
  const finish = (id: string, clicked: boolean) => {
    if (done.current) return;
    done.current = true;
    audio.current?.pause();
    release();
    setLeaving(true);
    void onDone(id, clicked);
  };

  useEffect(() => {
    let live = true;
    void fetchTutors().then((got) => {
      if (!live) return;
      if (!got) return finish("", false); // no list: the lesson starts with the tutor of the API
      const start = cardStart(got, setting);
      setList(got);
      setMode(start.mode);
      setPicked(start.tutor.id);
    });
    return () => {
      live = false;
      audio.current?.pause();
    };
  }, []); // eslint-disable-line react-hooks/exhaustive-deps -- once, when the card opens

  // the tutor is already chosen: the card leaves by itself
  useEffect(() => {
    if (!list || mode !== "known") return;
    const t = window.setTimeout(() => finish(picked, false), KNOWN_MS);
    return () => window.clearTimeout(t);
  }, [list, mode]); // eslint-disable-line react-hooks/exhaustive-deps -- the timer of the short card

  if (!list) return null;
  const tutor = list.tutors.find((t) => t.id === picked) ?? list.tutors[0];
  /** C2: one click chooses the tutor and plays its voice; the voice of the tutor clicked before
   * is cut at once (also when its sound had not come yet: `turn`). */
  const choose = async (id: string) => {
    setPicked(id);
    const el = (audio.current ??= new Audio());
    const mine = ++turn.current;
    setPlaying(id);
    try {
      await previewTutor(id, {
        stop: () => el.pause(),
        fetchUrl: async (tid) => {
          const body = (await (await fetch(phraseUrl(tid, "apercu"))).json()) as { url?: unknown };
          // another tutor clicked meanwhile, or the card left: this voice is never started
          return mine === turn.current && !done.current && typeof body.url === "string" ? body.url : null;
        },
        play: (url) => playPhrase(el, url, undefined, { card: true }),
      });
    } catch {
      // no preview (network): the card stays usable
    } finally {
      setPlaying((p) => (p === id && mine === turn.current ? "" : p));
    }
  };

  // C3: the logo at the top left of the screen, as on the home page (a link to it)
  const logo = (
    // a full load on purpose: the lesson being written is left for good
    // eslint-disable-next-line @next/next/no-html-link-for-pages
    <a className="tutor-choice-logo" href="/" data-testid="tutor-choice-logo" aria-label="Griboard, retour à l'accueil">
      Griboard
      <svg width="150" height="10" viewBox="0 0 150 10" aria-hidden="true">
        <path d="M2 6 Q70 1 148 5" stroke="#0E8C96" strokeWidth="4" fill="none" strokeLinecap="round" />
      </svg>
    </a>
  );
  if (mode === "known") {
    return (
      <div className="tutor-choice" data-testid="tutor-choice" data-mode="known">
        {logo}
        <section className="tutor-choice-known" role="dialog" aria-modal="true" aria-labelledby="tutor-choice-title">
          {/* eslint-disable-next-line @next/next/no-img-element -- a small static drawing */}
          <img src={portraitUrl(tutor.id)} alt="" width={64} height={64} />
          <div>
            <h2 id="tutor-choice-title">Tu travailles avec {tutor.name}</h2>
            <p>Ton tableau s&apos;écrit, la leçon commence dans un instant.</p>
          </div>
          <button type="button" className="tutor-choice-change" data-action="tutor-change" disabled={leaving}
            onClick={() => setMode("first")}>Changer</button>
          <span className="tutor-choice-timer" aria-hidden="true" style={{ animationDuration: `${KNOWN_MS}ms` }} />
        </section>
      </div>
    );
  }
  return (
    <div className="tutor-choice" data-testid="tutor-choice" data-mode="first">
        {logo}
      <section className="tutor-choice-card" role="dialog" aria-modal="true" aria-labelledby="tutor-choice-title">
        <h2 id="tutor-choice-title">Avec qui tu veux travailler ?</h2>
        <p className="tutor-choice-lead">Ton tableau s&apos;écrit pendant que tu choisis. Tu pourras changer de tuteur à tout moment.</p>
        <ul className="tutor-choice-grid">
          {list.tutors.map((t) => (
            <li key={t.id} className={t.id === picked ? "on" : ""} data-tutor={t.id} data-playing={playing === t.id ? "1" : undefined}>
              <button type="button" className="tutor-choice-pick" aria-pressed={t.id === picked} disabled={leaving}
                onClick={() => void choose(t.id)}>
                {/* eslint-disable-next-line @next/next/no-img-element -- a small static drawing */}
                <img src={portraitUrl(t.id)} alt="" width={84} height={84} />
                <span className="tutor-choice-name">{t.name}</span>
                <span className="tutor-choice-summary">{t.summary}</span>
              </button>
            </li>
          ))}
        </ul>
        <div className="tutor-choice-foot">
          <span>Les fois suivantes, ton tuteur est déjà choisi : tu gardes 5 s pour en changer.</span>
          <button type="button" className="tutor-choice-go" data-action="tutor-go" disabled={leaving}
            onClick={() => finish(tutor.id, true)}>{goLabel(tutor.name)}</button>
        </div>
      </section>
    </div>
  );
}
