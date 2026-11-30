"use client";
// Dev page (S05c): every engine (tables, trees, flows, timelines, crowds, icon arrays) with a
// few data sets, each board shown at the end of its step. Data: GET /scenario/vitrine/moteurs.
// The browser check of the text boxes runs on every board (data-issues on each figure).
import dynamic from "next/dynamic";
import { useCallback, useEffect, useMemo, useState } from "react";

import type { Theme } from "@/lib/board/Board";
import type { BoxIssue } from "@/lib/board/check";
import { DEFAULT_FONT, FONTS } from "@/lib/board/fonts";
import type { Prepared } from "@/lib/board/prepared";
import { stateAt } from "@/lib/board/state";
import { buildLesson } from "@/lib/board/timing";
import { buildTracks } from "@/lib/board/vars";
import type { Scenario } from "@/lib/scenario/types";

import "@/lib/board/fonts.css";
import "../lecteur/lecteur.css"; // board fonts

// MathJax runs in the browser only.
const Board = dynamic(() => import("@/lib/board/Board").then((m) => m.Board), { ssr: false });

type Ready = Prepared & { scenario: Scenario };
const NONE = new Set<string>();
const NO_SHIFT: Record<string, [number, number]> = {};

export default function Moteurs() {
  const [prepared, setPrepared] = useState<Ready | null>(null);
  const [error, setError] = useState("");
  const [theme, setTheme] = useState<Theme>("light");
  const [fontKey, setFontKey] = useState(DEFAULT_FONT.key);
  const [issues, setIssues] = useState<Record<string, BoxIssue[]>>({});
  const [fontsReady, setFontsReady] = useState(false);
  const font = FONTS.find((f) => f.key === fontKey) ?? DEFAULT_FONT;

  useEffect(() => {
    const p = new URLSearchParams(window.location.search);
    Promise.resolve().then(() => {
      if (p.get("theme") === "sombre") setTheme("dark");
      const police = p.get("police");
      if (police && FONTS.some((f) => f.key === police)) setFontKey(police);
    });
    Promise.all(FONTS.map((f) => document.fonts.load(`32px "${f.family}"`))).then(() => setFontsReady(true));
    (async () => {
      const raw = await (await fetch("/api/scenario/vitrine/moteurs")).json();
      const res = await fetch("/api/scenario/preparer", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(raw) });
      const body = await res.json();
      if (!body.scenario || !body.layout) setError(`scénario refusé : ${JSON.stringify(body.errors ?? body.detail)}`);
      else setPrepared(body);
    })().catch((e) => setError(String(e)));
  }, []);

  // the state of each board at the end of its step
  const boards = useMemo(() => {
    if (!prepared) return [];
    const sc = prepared.scenario;
    const lesson = buildLesson(sc);
    const tracks = buildTracks(sc, lesson, NONE);
    return sc.steps.map((step, s) => {
      const last = lesson.reduce((k, seg, i) => (seg.step === s ? i : k), -1);
      const state = stateAt(sc, lesson, { seg: last, t: lesson[last].dur }, NONE, tracks);
      return { id: step.id, title: sc.header.plan[s]?.title ?? step.id, state };
    });
  }, [prepared]);

  const onIssues = useCallback((id: string, list: BoxIssue[]) => {
    setIssues((old) => ({ ...old, [id]: list.filter((i) => i.kind !== "shifted") }));
  }, []);

  const flagged = Object.values(issues).reduce((n, l) => n + l.length, 0);
  return (
    <main style={{ padding: 16, fontFamily: "system-ui", background: theme === "dark" ? "#14181d" : "#fff", color: theme === "dark" ? "#ddd" : "#222" }}>
      <h1>Moteurs (dev)</h1>
      <p>
        <label>
          Thème{" "}
          <select value={theme} onChange={(e) => setTheme(e.target.value as Theme)} aria-label="Thème">
            <option value="light">Clair</option>
            <option value="dark">Sombre</option>
          </select>
        </label>{" "}
        <label>
          Police{" "}
          <select value={fontKey} onChange={(e) => setFontKey(e.target.value)} aria-label="Police">
            {FONTS.map((f) => <option key={f.key} value={f.key}>{f.label}</option>)}
          </select>
        </label>{" "}
        {prepared && <span data-cases={boards.length} data-flagged={flagged}>{boards.length} cas · {flagged} écart(s) de boîte</span>}
        {error && <span role="alert">{error}</span>}
      </p>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(560px, 1fr))", gap: 16 }}>
        {prepared && fontsReady && boards.map((b) => (
          <figure key={b.id} data-case={b.id} data-issues={issues[b.id]?.length ?? -1} style={{ margin: 0, border: "1px solid #8884", borderRadius: 8, padding: 6 }}>
            <Board prepared={prepared} state={b.state} theme={theme} font={font} openNotes={NONE} shifts={NO_SHIFT}
              onIssues={(list) => onIssues(b.id, list)} />
            <figcaption style={{ fontSize: 13 }}>
              {b.title}
              {(issues[b.id]?.length ?? 0) > 0 && <span style={{ color: "#C2185B" }}> · {issues[b.id].map((i) => i.msg).join(" ; ")}</span>}
            </figcaption>
          </figure>
        ))}
      </div>
    </main>
  );
}
