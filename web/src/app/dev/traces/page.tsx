"use client";
// Dev page (Q1): the traces of the oral interventions of a lesson, each miss put in one of the
// 4 stages (entendre, comprendre, exécuter, annoncer) by the API's simple rules, and the signals
// of the beta. Out of production: the API answers 404 there (the student's words are in them).
import { useEffect, useState } from "react";

import { LAST_TRACED } from "@/lib/lesson/oral";

type Board = { ids: string[]; etape: string; temps: number };
type Trace = {
  tour: number | null;
  chemin: string;
  ordre: string;
  transcription: string;
  nettoye: string;
  provisoire: string;
  echo: boolean;
  annonce: string;
  avant: Board | null;
  apres: Board | null;
  temps: Record<string, number>;
  decision: Record<string, unknown>;
  controles: string[];
  categories: Record<string, string>;
  signaux: string[];
};
type Answer = { id: string; traces: Trace[]; nombre: number; rates: Record<string, number>; signaux: Record<string, number> };

const STAGES: [string, string][] = [
  ["entendre", "Entendre"],
  ["comprendre", "Comprendre"],
  ["executer", "Exécuter"],
  ["annoncer", "Annoncer"],
];

const board = (b: Board | null) => (b ? `${b.etape || "—"} · ${b.temps.toFixed(1)} s · ${b.ids.length} élément(s)` : "—");
const secs = (t: Record<string, number>) =>
  Object.entries(t)
    .map(([k, v]) => `${k.replace("_", " ")} ${(v / 1000).toFixed(2)} s`)
    .join(", ") || "—";

export default function Traces() {
  const [id, setId] = useState("");
  const [data, setData] = useState<Answer | null>(null);
  const [error, setError] = useState("");

  const load = async (which: string) => {
    setError("");
    if (!which) return;
    const res = await fetch(`/api/generation/fil/${encodeURIComponent(which)}/traces`).catch(() => null);
    if (!res?.ok) {
      setData(null);
      return setError(res?.status === 404 ? "Leçon introuvable (ou page fermée en production)." : "L'API ne répond pas.");
    }
    setData((await res.json()) as Answer);
  };
  useEffect(() => {
    const asked = new URLSearchParams(window.location.search).get("id") ?? "";
    let last = "";
    try {
      last = localStorage.getItem(LAST_TRACED) ?? "";
    } catch {
      // storage refused
    }
    const first = asked || last;
    setId(first); // eslint-disable-line react-hooks/set-state-in-effect -- browser only
    void load(first);
  }, []);

  return (
    <main style={{ maxWidth: 1200, margin: "2rem auto", fontFamily: "system-ui", lineHeight: 1.45, fontSize: 14 }}>
      <h1>Traces de l&apos;oral</h1>
      <p>
        Une ligne par intervention orale. Un raté est rangé dans l&apos;une des 4 étapes : <b>entendre</b> (transcription définitive loin de la
        provisoire, écho filtré), <b>comprendre</b> (décision redemandée, « remets » dans les 10 s), <b>exécuter</b> (tableau d&apos;après
        différent du JSON), <b>annoncer</b> (refus de cohérence d&apos;une annonce).
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void load(id.trim());
        }}
      >
        <label>
          Leçon : <input value={id} onChange={(e) => setId(e.target.value)} data-testid="lesson-id" style={{ width: 220 }} />
        </label>{" "}
        <button type="submit">Afficher</button>
      </form>
      {error && <p style={{ color: "crimson" }}>{error}</p>}
      {data && (
        <>
          <p data-testid="summary">
            {data.nombre} trace(s) · {STAGES.map(([k, label]) => `${label} ${data.rates[k] ?? 0}`).join(" · ")}
            {Object.keys(data.signaux).length ? ` · signaux : ${Object.entries(data.signaux).map(([k, v]) => `${k} (${v})`).join(", ")}` : ""}
          </p>
          <table style={{ borderCollapse: "collapse", width: "100%" }}>
            <thead>
              <tr style={{ textAlign: "left", borderBottom: "2px solid #333" }}>
                <th>Tour</th>
                <th>Entendu</th>
                <th>Chemin et décision</th>
                <th>Dit</th>
                <th>Tableau avant → après</th>
                <th>Temps</th>
                <th>Raté</th>
              </tr>
            </thead>
            <tbody>
              {data.traces.map((t, i) => (
                <tr key={i} data-testid="trace" style={{ borderBottom: "1px solid #ddd", verticalAlign: "top", background: Object.keys(t.categories).length ? "#fff4f0" : undefined }}>
                  <td>{t.tour ?? "—"}</td>
                  <td>
                    <div>{t.transcription || "—"}</div>
                    {t.provisoire && t.provisoire !== t.transcription && <div style={{ color: "#777" }}>provisoire : {t.provisoire}</div>}
                    {t.echo && <div style={{ color: "#a60" }}>écho filtré</div>}
                  </td>
                  <td>
                    <b>{t.chemin || "—"}</b>
                    {t.ordre ? ` · ${t.ordre}` : ""}
                    <pre style={{ margin: 0, whiteSpace: "pre-wrap", fontSize: 12 }}>{JSON.stringify(t.decision)}</pre>
                    {t.controles.map((c, j) => (
                      <div key={j} style={{ color: "#a00" }}>
                        {c}
                      </div>
                    ))}
                  </td>
                  <td>{t.annonce || "—"}</td>
                  <td>
                    {board(t.avant)}
                    <br />→ {board(t.apres)}
                  </td>
                  <td>{secs(t.temps)}</td>
                  <td data-testid="stages">
                    {Object.entries(t.categories).map(([k, why]) => (
                      <div key={k}>
                        <b>{STAGES.find(([s]) => s === k)?.[1] ?? k}</b> : {why}
                      </div>
                    ))}
                    {t.signaux.map((s) => (
                      <div key={s} style={{ color: "#555" }}>
                        signal : {s}
                      </div>
                    ))}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </>
      )}
    </main>
  );
}
