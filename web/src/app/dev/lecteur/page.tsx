"use client";
// Dev page of the player (S04): paste a scenario, validate it with the API, play it.
// URL parameters (end-to-end test): ?exemple=cone&vitesse=10&pause=1&police=Kalam&theme=sombre
// The end-to-end test drives the player through `window.__player` (seek to a lesson time).
import dynamic from "next/dynamic";
import { useCallback, useEffect, useRef, useState } from "react";

import type { Theme } from "@/lib/board/Board";
import type { BoxIssue } from "@/lib/board/check";
import type { Perf, PlayerControl } from "@/lib/board/Player";
import { SPEEDS } from "@/lib/board/speeds";
import type { Prepared } from "@/lib/board/prepared";
import { DEFAULT_FONT, FONTS, clearWidths } from "@/lib/board/fonts";
import { EXAMPLES } from "@/lib/lesson/examples";
import type { Scenario } from "@/lib/scenario/types";

import "@/lib/board/fonts.css";
import "./lecteur.css";

// MathJax runs in the browser only (no server rendering of the board).
const Player = dynamic(() => import("@/lib/board/Player").then((m) => m.Player), { ssr: false });

const TEST_SPEED = 10;
type ThemeChoice = "auto" | Theme;

export default function Lecteur() {
  const [source, setSource] = useState("");
  const [prepared, setPrepared] = useState<(Prepared & { scenario: Scenario }) | null>(null);
  const [report, setReport] = useState<Prepared | null>(null);
  const [error, setError] = useState("");
  const [fontKey, setFontKey] = useState(DEFAULT_FONT.key);
  const [themeChoice, setThemeChoice] = useState<ThemeChoice>("auto");
  const [deviceDark, setDeviceDark] = useState(false);
  const [dev, setDev] = useState(false);
  const [rough, setRough] = useState(1);
  const [pause, setPause] = useState(false);
  const [fontsReady, setFontsReady] = useState(false);
  const [issues, setIssues] = useState<Record<string, BoxIssue & { font: string; theme: string }>>({});
  const [run, setRun] = useState(0); // a new run restarts the player
  const [checked, setChecked] = useState<Set<string>>(new Set()); // elements measured
  const [perf, setPerf] = useState<Perf | null>(null);
  const control = useRef<PlayerControl | null>(null);
  useEffect(() => {
    (window as unknown as { __player?: unknown }).__player = {
      seekTime: (t: number) => control.current?.seekTime(t),
      seekEnd: (i: number) => control.current?.seekEnd(i),
      segments: () => control.current?.segments() ?? [],
      motions: () => control.current?.motions() ?? [],
      play: () => control.current?.play(),
    };
    // calibration of the LaTeX measure (ink of a formula): MathJax as the board uses it
    import("@/lib/board/math").then((m) => {
      (window as unknown as { __tex?: unknown }).__tex = m.texToSvg;
    });
  }, []);

  const font = FONTS.find((f) => f.key === fontKey) ?? DEFAULT_FONT;
  const theme: Theme = themeChoice === "auto" ? (deviceDark ? "dark" : "light") : themeChoice;

  useEffect(() => {
    const mq = window.matchMedia("(prefers-color-scheme: dark)");
    const update = () => setDeviceDark(mq.matches);
    update();
    mq.addEventListener("change", update);
    Promise.all(FONTS.map((f) => document.fonts.load(`32px "${f.family}"`))).then(() => {
      clearWidths();
      setFontsReady(true);
    });
    return () => mq.removeEventListener("change", update);
  }, []);

  const play = useCallback(async (text: string) => {
    setError("");
    setPrepared(null);
    setIssues({});
    setChecked(new Set());
    let raw: unknown;
    try {
      raw = JSON.parse(text);
    } catch (e) {
      setError(`JSON illisible : ${(e as Error).message}`);
      return;
    }
    const res = await fetch("/api/scenario/preparer", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(raw),
    });
    const body = await res.json();
    if (!res.ok) {
      setError(`${res.status} : ${body.detail ?? "erreur"}`);
      return;
    }
    setReport(body);
    if (body.scenario && body.layout) {
      setPrepared(body);
      setRun((r) => r + 1);
    }
  }, []);

  const load = useCallback(
    async (name: string) => {
      const res = await fetch(`/api/scenario/exemples/${name}`);
      const text = JSON.stringify(await res.json(), null, 2);
      setSource(text);
      await play(text);
    },
    [play],
  );

  // URL parameters (used by the end-to-end test).
  const [params, setParams] = useState<URLSearchParams | null>(null);
  useEffect(() => {
    // read once after hydration (the page is pre-rendered without them)
    Promise.resolve(new URLSearchParams(window.location.search)).then((p) => {
      setParams(p);
      const police = p.get("police");
      if (police && FONTS.some((f) => f.key === police)) setFontKey(police);
      const th = p.get("theme");
      if (th === "sombre") setThemeChoice("dark");
      if (th === "clair") setThemeChoice("light");
      if (p.get("pause") === "1") setPause(true);
      if (p.get("dev") === "1") setDev(true);
      const r = p.get("trait");
      if (r !== null && !Number.isNaN(Number(r))) setRough(Number(r));
      const ex = p.get("exemple");
      if (ex) load(ex);
    });
  }, [load]);
  const startSpeed = Number(params?.get("vitesse") ?? 1);

  const onIssues = useCallback(
    (list: BoxIssue[], ids: string[]) => {
      setChecked((old) => (ids.every((i) => old.has(i)) ? old : new Set([...old, ...ids])));
      setIssues((old) => {
        let changed = false;
        const out = { ...old };
        for (const i of list) {
          const key = `${font.key}|${theme}|${i.id}|${i.kind}|${i.msg}`;
          if (!out[key]) {
            out[key] = { ...i, font: font.label, theme };
            changed = true;
          }
        }
        return changed ? out : old;
      });
    },
    [font, theme, setChecked],
  );

  const issueList = Object.values(issues);
  const flagged = issueList.filter((i) => i.kind !== "shifted");
  return (
    <main className="lecteur">
      <h1>Lecteur du tableau (dev)</h1>
      <div className="bar">
        {EXAMPLES.map((n) => (
          <button key={n} onClick={() => load(n)} data-example={n}>
            Exemple « {n} »
          </button>
        ))}
        <label>
          Police{" "}
          <select value={fontKey} onChange={(e) => { clearWidths(); setFontKey(e.target.value); }} aria-label="Police">
            {FONTS.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}
          </select>
        </label>
        <label>
          Thème{" "}
          <select value={themeChoice} onChange={(e) => setThemeChoice(e.target.value as ThemeChoice)} aria-label="Thème">
            <option value="auto">Appareil</option>
            <option value="light">Clair</option>
            <option value="dark">Sombre</option>
          </select>
        </label>
        <label><input type="checkbox" checked={dev} onChange={(e) => setDev(e.target.checked)} /> Mode développeur</label>
        <label>
          Trait fait main{" "}
          <input type="range" min={0} max={1.5} step={0.25} value={rough} onChange={(e) => setRough(Number(e.target.value))} aria-label="Trait fait main" />{" "}
          {rough === 0 ? "désactivé" : rough}
        </label>
        <label><input type="checkbox" checked={pause} onChange={(e) => setPause(e.target.checked)} /> Pause à chaque fin d’étape</label>
      </div>
      <textarea value={source} onChange={(e) => setSource(e.target.value)} placeholder="Coller un scénario JSON ici" aria-label="Scénario" />
      <div className="bar">
        <button className="primary" onClick={() => play(source)} data-action="validate">Valider et jouer</button>
        {error && <span className="report err">{error}</span>}
      </div>
      {report && (
        <div className="report" data-report={report.ok ? "ok" : "ko"}>
          <strong>{report.ok ? "Scénario valide" : "Scénario refusé"}</strong> · {report.fixes.length} correction(s), {report.errors.length} erreur(s)
          <ul>
            {report.fixes.map((f, i) => <li key={`f${i}`} className="fix">{f.step} · {f.id} : {f.msg}</li>)}
            {report.errors.map((e, i) => (
              <li key={`e${i}`} className="err">
                [{e.type}] {e.step} {e.beat} : {e.msg}{e.suggest ? ` → ${e.suggest}` : ""}
              </li>
            ))}
          </ul>
        </div>
      )}
      {prepared && fontsReady && (
        <Player key={run} prepared={prepared} theme={theme} font={font} dev={dev} rough={rough}
          speeds={[...SPEEDS, TEST_SPEED]} initialSpeed={startSpeed} autoplay={params?.has("exemple") ?? false}
          pauseAtStepEnd={pause} onIssues={onIssues} onPerf={setPerf} controlRef={control} />
      )}
      {prepared && (
        <p className="perf" data-fps={perf ? perf.fps.toFixed(0) : ""}>
          {perf
            ? `${perf.fps.toFixed(0)} images/s · ${perf.frameMs.toFixed(1)} ms de calcul et rendu par image · pire écart ${perf.worstMs.toFixed(0)} ms`
            : "Images par seconde : mesurées pendant la lecture"}
        </p>
      )}
      <section className="issues" data-issues={flagged.length} data-checked={checked.size}>
        <h2>Écarts mesurés dans le navigateur ({checked.size} élément(s) mesuré(s), {flagged.length} signalé(s), {issueList.length - flagged.length} décalage(s) auto)</h2>
        <ul>
          {issueList.map((i, k) => (
            <li key={k} className={i.kind} data-issue={i.kind}>
              [{i.font}, {i.theme === "dark" ? "sombre" : "clair"}] {i.id} : {i.msg}
            </li>
          ))}
        </ul>
      </section>
    </main>
  );
}
