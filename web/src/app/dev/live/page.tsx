"use client";
// Dev page (S13t): Gribou answers live through Gemini Live. Choose a tone (Copain, Premier de
// la classe, Prof: each its Gemini voice), speak (button, or automatic: the exchange is opened
// only when a voice is detected, closed at the end of speech). Gribou comes near the board,
// « Gribou te répond », hops while it speaks, then says « Je laisse {tuteur} continuer ! » and
// goes back to its corner. Shown: end of speech → first sound, durations, cost of each exchange,
// and the estimate of a lesson with ≈ 2 min of exchanges compared to today.
import { useEffect, useRef, useState } from "react";

import { exchangeCost, lessonLiveEstimate, openLiveExchange, PRICE_IN_MIN, PRICE_OUT_MIN, type LiveExchangeHandle } from "@/lib/lesson/gemini-live";
import { GribouFigure } from "@/lib/lesson/GribouFigure";
import { startVoiceWatch, type VoiceWatch } from "@/lib/lesson/interrupt";
import { GRIBOU_TONES, type GribouTone } from "@/lib/lesson/gemini-live";
import { listen, type Listening } from "@/lib/lesson/speech";

const VOICES: Record<GribouTone, string> = { copain: "Puck", premier: "Sadaltager", prof: "Charon" };
const TODAY_PER_MIN = 0.015; // $ per active minute, Haiku + Speechify (SPEC, 05/12/2026)

interface Row { ton: string; heard: string; said: string; firstMs: number | null; inS: number; outS: number; cost: number }

export default function Live() {
  const [ton, setTon] = useState<GribouTone>("copain");
  const [sujet, setSujet] = useState("La dérivée d'une fonction");
  const [tuteur, setTuteur] = useState("Inès");
  const [board, setBoard] = useState("f'(a) = lim (f(a+h) − f(a)) / h\nf(x) = x², f'(x) = 2x\nLa dérivée est la pente de la tangente");
  const [phase, setPhase] = useState<"idle" | "listening" | "answering">("idle");
  const [speaking, setSpeaking] = useState(false);
  const [auto, setAuto] = useState(false);
  const [rows, setRows] = useState<Row[]>([]);
  const [error, setError] = useState("");
  const current = useRef<LiveExchangeHandle | null>(null);
  const row = useRef<Row | null>(null);
  const watch = useRef<VoiceWatch | null>(null);
  const rec = useRef<Listening | null>(null);

  useEffect(() => () => {
    current.current?.cancel();
    watch.current?.stop();
    rec.current?.cancel();
  }, []);

  const start = async () => {
    if (current.current) return;
    setError("");
    const r: Row = { ton: GRIBOU_TONES.find((t) => t.id === ton)!.label, heard: "", said: "", firstMs: null, inS: 0, outS: 0, cost: 0 };
    row.current = r;
    setPhase("listening");
    try {
      current.current = await openLiveExchange(
        { ton, sujet, tuteur, tableau: board.split("\n").filter(Boolean).map((texte, i) => ({ id: `b${i + 1}`, texte })) },
        {
          onHeard: (t) => { r.heard += t; setRows((x) => [...x]); },
          onSaid: (t) => { r.said += t; setRows((x) => [...x]); },
          onFirstSound: (ms) => { r.firstMs = ms; },
          onSpeaking: (s) => {
            setSpeaking(s);
            if (!s) finishRow();
          },
          onDone: (d) => {
            r.inS = d.audio_entree_s;
            r.outS = d.audio_sortie_s;
            r.cost = d.cout || exchangeCost(d.audio_entree_s, d.audio_sortie_s);
            setRows((x) => [r, ...x.filter((y) => y !== r)].slice(0, 12));
          },
          onError: (m) => { setError(m); finishRow(); },
        },
      );
      setRows((x) => [r, ...x].slice(0, 12));
    } catch (e) {
      setError(`Micro ou connexion : ${(e as Error)?.message ?? e}`);
      finishRow();
    }
  };
  const finishRow = () => {
    current.current = null;
    setPhase("idle");
    setSpeaking(false);
    watch.current?.pause(false);
  };
  const end = () => {
    current.current?.end();
    setPhase("answering");
  };

  // automatic: a detected voice opens the exchange, the end of the recognition closes it
  const toggleAuto = async (on: boolean) => {
    setAuto(on);
    if (!on) {
      watch.current?.stop();
      watch.current = null;
      return;
    }
    try {
      watch.current = await startVoiceWatch(() => {
        if (current.current || rec.current) return;
        watch.current?.pause(true);
        void start();
        rec.current = listen({
          onText: () => {},
          onDone: () => { rec.current = null; end(); },
          onError: () => { rec.current = null; end(); },
          transcribe: () => Promise.resolve(""),
        });
      });
    } catch (e) {
      setError(`Micro refusé : ${(e as Error)?.name ?? e}`);
      setAuto(false);
    }
  };

  const total = rows.reduce((s, r) => s + r.cost, 0);
  const firsts = rows.map((r) => r.firstMs).filter((x): x is number => x !== null);
  const live2 = lessonLiveEstimate(2, 6);
  const today2 = 2 * TODAY_PER_MIN;
  const gribouNear = phase !== "idle";

  return (
    <main className="dev-live" style={{ padding: 24, maxWidth: 980, margin: "0 auto" }}>
      <h1>Gribou en direct (Gemini Live)</h1>
      <p>Gemini Live est ouvert <b>seulement pendant que tu parles</b>, puis le temps de la réponse de Gribou.</p>

      <fieldset>
        <legend>Ton de Gribou</legend>
        {GRIBOU_TONES.map((t) => (
          <label key={t.id} style={{ marginRight: 16 }}>
            <input type="radio" name="ton" value={t.id} data-testid={`ton-${t.id}`} checked={ton === t.id} onChange={() => setTon(t.id)} />{" "}
            {t.label} <small>(voix {VOICES[t.id]})</small>
          </label>
        ))}
      </fieldset>
      <p>
        <label>Sujet <input value={sujet} onChange={(e) => setSujet(e.target.value)} size={40} /></label>{" "}
        <label>Tuteur <input value={tuteur} onChange={(e) => setTuteur(e.target.value)} size={10} /></label>
      </p>

      <section data-testid="live-stage" style={{ position: "relative", border: "2px solid #ccc", borderRadius: 8, background: "#fbfaf5", height: 260, margin: "12px 0" }}>
        <textarea aria-label="Tableau" value={board} onChange={(e) => setBoard(e.target.value)}
          style={{ fontFamily: "var(--font-hand, cursive)", fontSize: 22, width: "70%", height: 200, margin: 16, border: "none", background: "transparent", resize: "none" }} />
        <p style={{ position: "absolute", top: 8, right: 12, margin: 0, opacity: 0.7 }} data-testid="tutor-state">
          {gribouNear ? `${tuteur} : en pause` : `${tuteur} explique…`}
        </p>
        <div data-testid="gribou-live" data-near={gribouNear ? "1" : "0"} data-speaking={speaking ? "1" : "0"}
          style={{
            position: "absolute", transition: "all 0.5s ease",
            right: gribouNear ? "28%" : 8, bottom: gribouNear ? 70 : 8,
            transform: gribouNear ? "scale(1.5)" : "scale(1)",
            animation: speaking ? "gribou-talk 0.35s ease-in-out infinite alternate" : "none",
          }}>
          {gribouNear && (
            <span data-testid="gribou-bubble" style={{ position: "absolute", bottom: 58, left: -30, whiteSpace: "nowrap", background: "#fff", border: "1px solid #0E8C96", borderRadius: 10, padding: "2px 8px", fontSize: 11 }}>
              {phase === "listening" ? "Je t'écoute…" : "Gribou te répond"}
            </span>
          )}
          <GribouFigure mood={speaking ? "happy" : gribouNear ? "ask" : ""} />
        </div>
        <style>{"@keyframes gribou-talk { from { translate: 0 0 } to { translate: 0 -6px } }"}</style>
      </section>

      <p>
        {phase === "idle" && <button type="button" data-testid="live-speak" onClick={() => void start()}>🎙️ Parler à Gribou</button>}
        {phase === "listening" && <button type="button" data-testid="live-end" onClick={end}>J&apos;ai fini</button>}
        {phase === "answering" && <button type="button" onClick={() => { current.current?.cancel(); finishRow(); }}>Couper Gribou</button>}
        {" "}
        <label><input type="checkbox" checked={auto} onChange={(e) => void toggleAuto(e.target.checked)} /> Automatique (ouvert quand une voix est détectée)</label>
      </p>
      {error && <p role="alert" style={{ color: "#b00" }}>{error}</p>}

      <h2>Échanges</h2>
      <table data-testid="live-rows">
        <thead><tr><th>Ton</th><th>Tu as dit</th><th>Gribou</th><th>Fin de parole → 1er son</th><th>Écouté / dit</th><th>Coût</th></tr></thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              <td>{r.ton}</td><td>{r.heard || "…"}</td><td>{r.said || "…"}</td>
              <td>{r.firstMs === null ? "—" : `${r.firstMs} ms`}</td>
              <td>{r.inS.toFixed(1)} s / {r.outS.toFixed(1)} s</td><td>{r.cost.toFixed(4)} $</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p data-testid="live-total">
        Total : {total.toFixed(4)} $ · délai médian : {firsts.length ? `${[...firsts].sort((a, b) => a - b)[Math.floor(firsts.length / 2)]} ms` : "—"}
      </p>

      <h2>Coût</h2>
      <p>
        Prix de <code>gemini-4-live</code> (page officielle de Google, lue le 06/12/2026) : audio écouté {PRICE_IN_MIN} $/min,
        audio dit {PRICE_OUT_MIN} $/min, texte en entrée 0,75 $ par million de jetons.
      </p>
      <p data-testid="live-estimate">
        Leçon avec ≈ 2 min d&apos;échanges (1 min l&apos;élève, 1 min Gribou, 6 échanges) : <b>≈ {live2.toFixed(3)} $</b> par Gemini Live,
        contre ≈ {today2.toFixed(3)} $ pour 2 min de leçon aujourd&apos;hui (Haiku + Speechify, ≈ {TODAY_PER_MIN} $/min active).
      </p>
    </main>
  );
}
