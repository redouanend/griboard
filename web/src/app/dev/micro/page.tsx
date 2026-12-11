"use client";
// Dev page (S13d): the microphone of the continuous listening, live. The level measured, the
// threshold (× the factor when « Le tuteur parle » is ticked), the AudioContext state, each
// « voix détectée », and the transcript of the browser's recognition started by it (as in a
// lesson). The thresholds are kept in the browser and read by the lesson at its next start.
import { useEffect, useRef, useState } from "react";

import { clearTuning, DEFAULT_TUNING, readTuning, saveTuning, startVoiceWatch, type MicReading, type MicTuning, type VoiceWatch } from "@/lib/lesson/interrupt";
import { listen, micKind, type Listening } from "@/lib/lesson/speech";

const SCALE = 0.2; // the meter goes from 0 to this RMS

export default function Micro() {
  const [tuning, setTuning] = useState<MicTuning>(DEFAULT_TUNING);
  const [on, setOn] = useState(false);
  const [error, setError] = useState("");
  const [reading, setReading] = useState<MicReading | null>(null);
  const [peak, setPeak] = useState(0);
  const [detections, setDetections] = useState<string[]>([]);
  const [tutor, setTutor] = useState(false);
  const [heard, setHeard] = useState("");
  const watch = useRef<VoiceWatch | null>(null);
  const rec = useRef<Listening | null>(null);

  useEffect(() => setTuning(readTuning()), []); // eslint-disable-line react-hooks/set-state-in-effect -- browser only
  useEffect(() => watch.current?.setTutorSpeaking(tutor), [tutor]);
  useEffect(() => () => {
    watch.current?.stop();
    rec.current?.cancel();
  }, []);

  const start = async () => {
    setError("");
    try {
      const w = await startVoiceWatch(
        () => {
          setDetections((d) => [new Date().toLocaleTimeString("fr-FR"), ...d].slice(0, 8));
          if (rec.current) return;
          watch.current?.pause(true); // as in a lesson: the recognition listens
          rec.current = listen({
            onText: setHeard,
            onDone: (t) => {
              rec.current = null;
              setHeard(t || "(rien reconnu)");
              watch.current?.pause(false);
            },
            onError: (m) => {
              rec.current = null;
              setHeard(m);
              watch.current?.pause(false);
            },
            // Q1: the e2e « oral-audio » gives a simulated Voxtral (the recording's own text)
            transcribe: (audio) =>
              (window as { __transcribe?: (a: Blob) => Promise<string> }).__transcribe?.(audio) ??
              Promise.resolve("(secours Voxtral : pas appelé sur cette page)"),
          });
        },
        {
          tuning,
          dev: true,
          onLevel: (r) => {
            setReading(r);
            setPeak((p) => Math.max(r.rms, p * 0.97));
          },
        },
      );
      w.setTutorSpeaking(tutor);
      watch.current = w;
      setOn(true);
    } catch (e) {
      setError(`Micro refusé ou absent : ${(e as Error)?.name ?? e}`);
    }
  };
  const stop = () => {
    watch.current?.stop();
    watch.current = null;
    rec.current?.cancel();
    rec.current = null;
    setOn(false);
  };
  const change = (k: keyof MicTuning, v: number) => {
    const t = { ...tuning, [k]: v };
    setTuning(t);
    saveTuning(t);
    if (on) {
      stop(); // the watch reads the tuning at its start
      window.setTimeout(() => void start(), 0);
    }
  };

  const threshold = tuning.level * (tutor ? tuning.factor : 1);
  const pct = (v: number) => `${Math.min(100, (v / SCALE) * 100)}%`;
  return (
    <main style={{ maxWidth: 720, margin: "2rem auto", fontFamily: "system-ui", lineHeight: 1.5 }}>
      <h1>Diagnostic du micro</h1>
      <p>
        Navigateur : reconnaissance <b data-testid="kind">{micKind()}</b>. Parle : la barre doit dépasser le trait rouge pendant {tuning.minMs} ms pour
        « voix détectée ». Les réglages sont gardés dans ce navigateur et lus au prochain démarrage d&apos;une leçon.
      </p>
      <p>
        {on ? <button onClick={stop}>Arrêter</button> : <button onClick={() => void start()} data-testid="start">Démarrer le micro</button>}{" "}
        <label>
          <input type="checkbox" checked={tutor} onChange={(e) => setTutor(e.target.checked)} /> Le tuteur parle (seuil × {tuning.factor})
        </label>
      </p>
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      <div style={{ position: "relative", height: 28, background: "#eee", borderRadius: 6, overflow: "hidden" }} aria-label="Niveau du micro">
        <div style={{ width: pct(reading?.rms ?? 0), height: "100%", background: (reading?.rms ?? 0) >= threshold ? "#2a9d8f" : "#999" }} />
        <div style={{ position: "absolute", top: 0, left: pct(peak), width: 2, height: "100%", background: "#333" }} title="pic" />
        <div style={{ position: "absolute", top: 0, left: pct(threshold), width: 3, height: "100%", background: "crimson" }} title="seuil" />
      </div>
      <table style={{ marginTop: 12 }}>
        <tbody>
          <tr><td>Niveau (RMS)</td><td data-testid="rms">{(reading?.rms ?? 0).toFixed(4)}</td></tr>
          <tr><td>Pic récent</td><td>{peak.toFixed(4)}</td></tr>
          <tr><td>Seuil appliqué</td><td data-testid="threshold">{threshold.toFixed(4)}</td></tr>
          <tr><td>AudioContext</td><td data-testid="context">{reading?.context ?? "—"}{reading?.context === "suspended" ? " (clique dans la page pour le reprendre)" : ""}</td></tr>
          <tr><td>Détection en pause</td><td>{reading?.paused ? "oui (la reconnaissance écoute)" : "non"}</td></tr>
          <tr><td>Voix détectée</td><td data-testid="detections">{detections.length ? detections.join(", ") : "pas encore"}</td></tr>
          <tr><td>Reconnu</td><td data-testid="heard">{heard || "—"}</td></tr>
        </tbody>
      </table>
      <h2>Seuils</h2>
      <p>
        <label>
          Seuil (tuteur silencieux) : {tuning.level.toFixed(3)}{" "}
          <input type="range" min={0.002} max={0.15} step={0.001} value={tuning.level} onChange={(e) => change("level", Number(e.target.value))} />
        </label>
        <br />
        <label>
          Facteur pendant que le tuteur parle : {tuning.factor.toFixed(1)}{" "}
          <input type="range" min={1} max={6} step={0.1} value={tuning.factor} onChange={(e) => change("factor", Number(e.target.value))} />
        </label>
        <br />
        <label>
          Durée minimale : {tuning.minMs} ms{" "}
          <input type="range" min={100} max={1000} step={50} value={tuning.minMs} onChange={(e) => change("minMs", Number(e.target.value))} />
        </label>
        <br />
        <button onClick={() => { setTuning(DEFAULT_TUNING); clearTuning(); }}>Calibrage automatique</button>
      </p>
      <p style={{ color: "#666" }}>
        Repère : choisis un seuil au-dessus du pic quand tu te tais (bruit de la pièce), et en dessous du niveau quand tu parles normalement. Coche
        « Le tuteur parle » et lance une vidéo à côté (sans casque) : la voix de l&apos;ordinateur ne doit pas être détectée.
      </p>
    </main>
  );
}
